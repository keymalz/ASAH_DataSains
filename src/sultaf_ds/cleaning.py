"""Pipeline cleaning workbook mentah Sultaf -> tabel bersih + antrean review + statistik QA.

Workbook mentah hanya dibaca. Semua keputusan pembersihan dicatat sebagai
baris di ``review_queue`` (perlu dicek manusia) atau ``cleaning_log``
(perubahan otomatis yang aturannya jelas), lengkap dengan nomor baris Excel
sumber agar bisa dilacak.

Phase 2:
* Setiap baris mentah punya jejak (``lineage``): DIPERTAHANKAN, DUPLIKAT_*,
  atau DIKELUARKAN beserta alasan. ``rekonsiliasi`` memastikan jumlahnya cocok.
* Enrichment v1 (kategori, atribut toko) dipisah ke ``enrichment.py``.
* Deteksi outlier punya dua varian: ``dua_sisi`` (QA retrospektif, memakai
  minggu sebelum DAN sesudah) dan ``kausal`` (hanya minggu sebelumnya, aman
  dipakai untuk fitur model / kondisi real-time).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from . import enrichment as E
from . import parsers as P

SHEETS = {
    "katalog": "Katalog Bahan",
    "resep": "Resep Standar",
    "komposisi": "Komposisi Resep",
    "penawaran": "Supplier dan Penawaran",
    "intent": "Kalimat Intent Berlabel",
    "kasus_uji": "Kasus Uji Draft Belanja",
    "readme": "README",
}
# sheet data -> tabel bersih yang barisnya bisa ditelusuri 1:1 ke baris mentah
SHEET_TABLE = {
    "Katalog Bahan": "katalog_bahan",
    "Resep Standar": "resep_standar",
    "Komposisi Resep": "komposisi_resep",
    "Supplier dan Penawaran": "riwayat_penawaran",
    "Kalimat Intent Berlabel": "intent_berlabel",
    "Kasus Uji Draft Belanja": "kasus_uji_draft",
}
DROP_COLUMNS = ["Not_Useful_Column"]
SOURCE_SYNTHETIC = "SINTETIS_MENTAH (dataset_sintetis_sultaf_jogja_MENTAH.xlsx)"
INTENT_LABELS = {"buat_draft_belanja", "cek_harga", "cari_toko", "cek_ketersediaan",
                 "ubah_porsi", "tanya_resep", "di_luar_topik"}
# Rasio harga terhadap median deret toko-bahan di sekitarnya yang dianggap mencurigakan.
# Dipilih dari penalaran (harga >2x atau <0,4x harga tetangga), lalu DICEK terhadap label v1.
# Karena aturan disesuaikan setelah melihat v1 (kasus telur), hasil 104/104 = in-sample.
# Evaluasi independen: src/sultaf_ds/validation.py.
OUTLIER_HIGH, OUTLIER_LOW = 2.0, 0.4
OUTLIER_WINDOW = 3          # minggu di tiap sisi untuk varian dua_sisi
OUTLIER_CAUSAL_LOOKBACK = 6  # minggu sebelumnya untuk varian kausal
OUTLIER_CAUSAL_MIN = 3       # minimal titik sebelumnya agar varian kausal dihitung

STATUS_DIPERTAHANKAN = "DIPERTAHANKAN"
STATUS_DUP_IDENTIK = "DUPLIKAT_IDENTIK_DIGABUNG"
STATUS_DUP_KONFLIK = "DUPLIKAT_BERTENTANGAN_TIDAK_DIPAKAI"
STATUS_KELUAR = "DIKELUARKAN"


@dataclass
class CleanResult:
    tables: dict[str, pd.DataFrame]
    review: pd.DataFrame
    log: pd.DataFrame
    qa: dict = field(default_factory=dict)
    lineage: pd.DataFrame | None = None
    rekonsiliasi: pd.DataFrame | None = None


class _Recorder:
    def __init__(self) -> None:
        self.review: list[dict] = []
        self.log: list[dict] = []
        self.lineage: list[dict] = []

    def flag(self, sheet, excel_row, key, code, detail, action):
        self.review.append(dict(sheet=sheet, baris_excel=excel_row, kunci=key, kode_isu=code,
                                detail=detail, tindakan=action))

    def note(self, sheet, code, n, detail):
        if n:
            self.log.append(dict(sheet=sheet, kode_perubahan=code, jumlah_baris=int(n), detail=detail))

    def trace(self, sheet, excel_row, status, reason, representative=None):
        """Catat nasib baris mentah yang TIDAK menjadi baris tabel bersih."""
        self.lineage.append(dict(sheet=sheet, baris_excel=int(excel_row), status=status, alasan=reason,
                                 baris_excel_wakil=None if representative is None else int(representative)))

    def exclude(self, sheet, rows: pd.DataFrame, reason: str):
        for v in rows["baris_excel"]:
            self.trace(sheet, v, STATUS_KELUAR, reason)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_raw(path: Path) -> dict[str, pd.DataFrame]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Workbook mentah tidak ditemukan: {path}. Salin file asli ke data/raw/ (lihat README, Setup).")
    frames = pd.read_excel(path, sheet_name=None, dtype=object)
    missing = [s for s in SHEETS.values() if s not in frames]
    if missing:
        raise ValueError(f"Sheet tidak ditemukan di workbook mentah: {missing}")
    out = {}
    for key, name in SHEETS.items():
        df = frames[name].copy()
        df.insert(0, "baris_excel", df.index + 2)  # baris 1 = header
        out[key] = df
    return out


# ======================================================================= katalog
def clean_katalog(df: pd.DataFrame, rec: _Recorder) -> pd.DataFrame:
    sheet = SHEETS["katalog"]
    d = df.drop(columns=DROP_COLUMNS, errors="ignore").copy()
    d["id_bahan"] = d["id_bahan"].map(P.clean_text).str.upper()
    blank_id = d["id_bahan"].isna()
    rec.exclude(sheet, d[blank_id], "id_bahan_kosong")
    for _, row in d[blank_id].iterrows():
        rec.flag(sheet, row.baris_excel, None, "id_kosong", "id_bahan kosong", "dikeluarkan")
    d = d[~blank_id]
    before = d["nama_bahan"].copy()
    d["nama_bahan"] = d["nama_bahan"].map(P.clean_text).map(lambda t: P.normalize_case(t, "sentence"))
    rec.note(sheet, "nama_dirapikan", (before.astype(str) != d["nama_bahan"].astype(str)).sum(),
             "spasi/karakter nyasar di tepi dibuang; nama SELURUH kapital/kecil diubah ke huruf kalimat")
    before = d["alias_nama"].copy()
    d["alias_nama"] = d["alias_nama"].map(P.normalize_aliases)
    rec.note(sheet, "alias_diseragamkan", (before.astype(str) != d["alias_nama"].astype(str)).sum(),
             "pemisah alias ',', '/', ' / ' diganti '|' dan huruf kecil")
    d["spesifikasi"] = d["spesifikasi"].map(P.clean_text)
    before = d["satuan_baku"].copy()
    d["satuan_baku"] = d["satuan_baku"].map(P.canonical_unit)
    rec.note(sheet, "satuan_diseragamkan", (before.astype(str) != d["satuan_baku"].astype(str)).sum(),
             "g/gr/gram/G/Gram -> g; ml/mL/mili -> ml; Lembar -> lembar")
    d["dimensi_satuan"] = d["satuan_baku"].map(lambda u: P.parse_unit(u).dimension if P.parse_unit(u) else None)
    d["sumber_data"] = d["sumber_data"].map(P.clean_text)
    # Label asal entri di workbook mentah menyebut nama pembuat; nama itu dibuang dari keluaran (mentah tidak diubah)
    d["sumber_data"] = d["sumber_data"].str.replace(r"\([A-Za-z]+, (?=\d)", "(", regex=True)
    raw_dummy = d["is_dummy"].copy()
    d["is_dummy"] = d["is_dummy"].map(P.parse_bool)
    for _, row in d[d["is_dummy"].isna()].iterrows():
        rec.flag(sheet, row.baris_excel, row.id_bahan, "is_dummy_kosong",
                 f"is_dummy={raw_dummy[_]!r}", "diisi True karena sumber_data berlabel SINTETIS")
    d["is_dummy"] = d["is_dummy"].where(d["is_dummy"].notna(), d["sumber_data"].fillna("").str.contains("SINTETIS"))
    rec.note(sheet, "is_dummy_diseragamkan", raw_dummy.notna().sum(), "Y/Ya/Yes/1/TRUE -> True")

    d, _ = _dedupe(d, ["id_bahan"], sheet, rec, compare_cols=["nama_bahan", "alias_nama", "spesifikasi", "satuan_baku"])
    for _, row in d[d["satuan_baku"].isna() | d["nama_bahan"].isna()].iterrows():
        rec.flag(sheet, row.baris_excel, row.id_bahan, "atribut_wajib_kosong", "nama/satuan kosong", "tetap disimpan, perlu dilengkapi")
    for _, row in d[d["spesifikasi"].isna()].iterrows():
        rec.flag(sheet, row.baris_excel, row.id_bahan, "spesifikasi_kosong", "spesifikasi kosong di sumber",
                 "dibiarkan kosong; minta spesifikasi ke koki/Sultaf")
    d = d.rename(columns={"baris_excel": "sumber_baris_excel"})
    cols = ["id_bahan", "nama_bahan", "alias_nama", "spesifikasi", "satuan_baku", "dimensi_satuan",
            "sumber_data", "is_dummy", "sumber_baris_excel", "sumber_baris_excel_digabung"]
    return d[cols].sort_values("id_bahan").reset_index(drop=True)


# ======================================================================= resep
def clean_resep(df: pd.DataFrame, rec: _Recorder) -> pd.DataFrame:
    sheet = SHEETS["resep"]
    d = df.drop(columns=DROP_COLUMNS, errors="ignore").copy()
    d["recipe_id"] = d["recipe_id"].map(P.clean_text).str.upper()
    blank_id = d["recipe_id"].isna()
    rec.exclude(sheet, d[blank_id], "recipe_id_kosong")
    d = d[~blank_id]
    before = d["nama_menu"].copy()
    d["nama_menu"] = d["nama_menu"].map(P.clean_text).map(lambda t: P.normalize_case(t, "title"))
    rec.note(sheet, "nama_menu_dirapikan", (before.astype(str) != d["nama_menu"].astype(str)).sum(),
             "spasi tepi, garis bawah nyasar, nama kapital semua -> Huruf Judul")
    before = d["porsi_dasar"].copy()
    d["porsi_dasar"] = d["porsi_dasar"].map(P.parse_count)
    rec.note(sheet, "porsi_teks_diparse", before.map(lambda v: isinstance(v, str)).sum(), "'10 porsi'/'10 pax' -> 10")
    for _, row in d[d["porsi_dasar"].isna()].iterrows():
        rec.flag(sheet, row.baris_excel, row.recipe_id, "porsi_tidak_valid", "porsi_dasar kosong/tidak terbaca", "dibiarkan kosong")
    d["satuan_porsi"] = "porsi"
    d, _ = _dedupe(d, ["recipe_id"], sheet, rec, compare_cols=["nama_menu", "porsi_dasar"])
    d["sumber_data"] = SOURCE_SYNTHETIC
    d["is_dummy"] = True
    d = d.rename(columns={"baris_excel": "sumber_baris_excel"})
    return d[["recipe_id", "nama_menu", "porsi_dasar", "satuan_porsi", "sumber_data", "is_dummy",
              "sumber_baris_excel", "sumber_baris_excel_digabung"]].sort_values("recipe_id").reset_index(drop=True)


# ======================================================================= komposisi
def clean_komposisi(df: pd.DataFrame, rec: _Recorder, katalog: pd.DataFrame, resep: pd.DataFrame) -> pd.DataFrame:
    sheet = SHEETS["komposisi"]
    d = df.drop(columns=DROP_COLUMNS, errors="ignore").copy()
    d["recipe_id"] = d["recipe_id"].map(P.clean_text).str.upper()
    d["id_bahan"] = d["id_bahan"].map(P.clean_text).str.upper()
    base = katalog.set_index("id_bahan")["satuan_baku"]
    rows = []
    for _, r in d.iterrows():
        qty, inline_unit = P.parse_quantity(r["jumlah_untuk_porsi_dasar"])
        col_unit = P.canonical_unit(r["satuan"])
        target = base.get(r["id_bahan"])
        flags = []
        unit_used = inline_unit or col_unit
        if inline_unit and col_unit and inline_unit != col_unit:
            flags.append("satuan_di_jumlah_beda_kolom")
            rec.flag(sheet, r.baris_excel, f"{r.recipe_id}/{r.id_bahan}", "satuan_di_jumlah_beda_kolom",
                     f"jumlah={r.jumlah_untuk_porsi_dasar!r}, kolom satuan={r.satuan!r}",
                     "aturan: satuan yang menempel di angka dipakai, lalu dikonversi ke satuan baku")
        if unit_used is None and qty is not None and target is not None:
            unit_used = target
            flags.append("satuan_kosong_diisi_satuan_baku")
            rec.flag(sheet, r.baris_excel, f"{r.recipe_id}/{r.id_bahan}", "satuan_kosong",
                     f"satuan={r.satuan!r}", f"diasumsikan satuan baku katalog ({target}); perlu konfirmasi")
        factor = P.conversion_factor(unit_used, target) if (unit_used and target) else None
        qty_base = qty * factor if (qty is not None and factor is not None) else None
        if qty is None:
            flags.append("jumlah_tidak_terbaca")
            rec.flag(sheet, r.baris_excel, f"{r.recipe_id}/{r.id_bahan}", "jumlah_tidak_terbaca",
                     f"jumlah={r.jumlah_untuk_porsi_dasar!r}", "jumlah dibiarkan kosong")
        elif factor is None:
            flags.append("konversi_tidak_sah")
            rec.flag(sheet, r.baris_excel, f"{r.recipe_id}/{r.id_bahan}", "konversi_tidak_sah",
                     f"{qty} {unit_used} -> {target}", "jumlah baku dibiarkan kosong")
        rows.append(dict(recipe_id=r.recipe_id, id_bahan=r.id_bahan, jumlah_untuk_porsi_dasar=qty_base,
                         satuan=target, jumlah_sumber=str(r.jumlah_untuk_porsi_dasar),
                         satuan_sumber=None if P.is_blank(r.satuan) else str(r.satuan),
                         flag_cleaning="|".join(flags) or None, baris_excel=r.baris_excel))
    out = pd.DataFrame(rows)
    rec.note(sheet, "jumlah_berunit_diparse", out["jumlah_sumber"].str.contains(r"[a-zA-Z]").sum(),
             "angka seperti '0.5 kg' dipisah dan dikonversi ke satuan baku")
    # duplikat: pilih baris yang tidak perlu asumsi satuan bila nilai jumlahnya sama
    out["_asumsi"] = out["flag_cleaning"].fillna("").str.contains("satuan_kosong").astype(int)
    out = out.sort_values(["recipe_id", "id_bahan", "_asumsi", "baris_excel"])
    out, _ = _dedupe(out, ["recipe_id", "id_bahan"], sheet, rec, compare_cols=["jumlah_untuk_porsi_dasar"])
    out = out.drop(columns="_asumsi")
    # relasi
    for col, ref, name in [("recipe_id", set(resep.recipe_id), "resep"), ("id_bahan", set(katalog.id_bahan), "katalog")]:
        bad = out[~out[col].isin(ref)]
        for _, row in bad.iterrows():
            rec.flag(sheet, row.baris_excel, f"{row.recipe_id}/{row.id_bahan}", f"relasi_putus_{name}",
                     f"{col}={row[col]} tidak ada di {name}", "dikeluarkan dari tabel bersih")
        rec.exclude(sheet, bad, f"relasi_putus_{name}")
        out = out[out[col].isin(ref)]
    out["is_dummy"] = True
    out = out.rename(columns={"baris_excel": "sumber_baris_excel"})
    return out.sort_values(["recipe_id", "id_bahan"]).reset_index(drop=True)


# ======================================================================= outlier
def outlier_ratio_dua_sisi(values: pd.Series, groups: list[np.ndarray], window: int = OUTLIER_WINDOW):
    """Rasio harga ke median tetangga (``window`` titik di tiap sisi, tanpa titik itu sendiri).

    ``groups`` = daftar array index (urut waktu) per deret. Mengembalikan
    (rasio, jenis_jendela). Jenis jendela ``penuh`` / ``tepi_awal`` /
    ``tepi_akhir``. Titik ``tepi_akhir`` hanya punya tetangga masa lalu,
    sehingga statusnya SEMENTARA: bisa berubah saat minggu baru masuk.
    """
    ratio = np.full(len(values), np.nan)
    kind = np.full(len(values), None, dtype=object)
    for idx in groups:
        where = values.index.get_indexer(idx)
        s = values.to_numpy(dtype=float)[where]
        n = len(s)
        for pos in range(n):
            lo, hi = max(0, pos - window), min(n - 1, pos + window)
            neigh = np.concatenate([s[lo:pos], s[pos + 1:hi + 1]])
            neigh = neigh[~np.isnan(neigh)]
            med = np.median(neigh) if len(neigh) else np.nan
            ratio[where[pos]] = s[pos] / med if (med and not np.isnan(med)) else np.nan
            after, before = hi - pos, pos - lo
            kind[where[pos]] = ("penuh" if (after == window and before == window)
                                else "tepi_akhir" if after < window else "tepi_awal")
    return pd.Series(ratio, index=values.index), pd.Series(kind, index=values.index)


def outlier_ratio_kausal(values: pd.Series, group_keys: pd.Series | list,
                         lookback: int = OUTLIER_CAUSAL_LOOKBACK, min_periods: int = OUTLIER_CAUSAL_MIN) -> pd.Series:
    """Rasio harga ke median ``lookback`` titik SEBELUMNYA saja (tidak melihat masa depan).

    ``values`` harus sudah urut waktu di dalam tiap grup. NaN bila riwayat < ``min_periods``.
    """
    med = values.groupby(group_keys, sort=False).transform(
        lambda s: s.shift(1).rolling(lookback, min_periods=min_periods).median())
    return values / med


def is_outlier(ratio: pd.Series) -> pd.Series:
    return (ratio > OUTLIER_HIGH) | (ratio < OUTLIER_LOW)


def harga_banding(d: pd.DataFrame, harga="harga_per_satuan", harga_baku="harga_per_satuan_baku",
                  satuan="satuan_harga", faktor="faktor_ke_satuan_baku") -> pd.Series:
    """Nilai yang dibandingkan detektor outlier per deret (id_toko, id_bahan).

    Harga per satuan baku; bila konversi tidak sah (telur, roti pita) pakai harga asli
    karena satu deret memakai satuan harga yang sama. Deret bersatuan campur tanpa
    konversi sah -> NaN (tidak dibandingkan).
    """
    keys = [d["id_toko"], d["id_bahan"]]
    val = d[harga_baku].fillna(d[harga])
    mixed = d.groupby(keys)[satuan].transform("nunique").gt(1) \
        & d.groupby(keys)[faktor].transform(lambda s: s.isna().any())
    return val.where(~mixed)


# ======================================================================= toko + penawaran
def clean_penawaran(df: pd.DataFrame, rec: _Recorder, katalog: pd.DataFrame,
                    konversi: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    sheet = SHEETS["penawaran"]
    d = df.drop(columns=DROP_COLUMNS, errors="ignore").copy()
    d["id_toko"] = d["id_toko"].map(P.clean_text).str.upper()
    d["id_bahan"] = d["id_bahan"].map(P.clean_text).str.upper()

    # --- master toko: satu nama & satu link per id, dipilih dari varian terbanyak setelah dirapikan
    d["nama_toko_bersih"] = d["nama_toko"].map(P.clean_text)
    d["link_bersih"] = d["link_maps"].map(P.clean_text)
    toko = (d.dropna(subset=["id_toko"]).assign(nk=lambda x: x["nama_toko_bersih"].map(P.match_key))
              .groupby("id_toko")
              .agg(nama_key_unik=("nk", "nunique"),
                   nama_toko=("nama_toko_bersih", lambda s: _mode_mixed_case(s)),
                   link_maps=("link_bersih", lambda s: s.dropna().mode().iloc[0] if s.notna().any() else None),
                   link_unik=("link_bersih", "nunique"),
                   n_baris=("baris_excel", "size"))
              .reset_index())
    for _, t in toko[toko["nama_key_unik"] > 1].iterrows():
        rec.flag(sheet, None, t.id_toko, "nama_toko_berbeda", "satu id_toko punya >1 nama setelah dinormalisasi", "pakai nama terbanyak")
    rec.note(sheet, "varian_nama_toko_digabung", (d["nama_toko"] != d["id_toko"].map(toko.set_index("id_toko")["nama_toko"])).sum(),
             "varian huruf besar/kecil, spasi, '...', '/' pada nama toko disatukan per id_toko")
    rec.note(sheet, "varian_link_digabung", int((toko["link_unik"] - 1).clip(lower=0).sum()),
             "link_maps per toko punya beberapa varian penulisan; dipakai yang terbanyak")
    toko["is_dummy_harga_stok"] = True
    toko["label_data"] = "DATA DEMO: nama & alamat toko publik, harga/stok sintetis"
    toko = toko[["id_toko", "nama_toko", "link_maps", "is_dummy_harga_stok", "label_data", "n_baris"]] \
        .rename(columns={"n_baris": "n_baris_penawaran_mentah"})

    # --- nilai per baris
    parsed = d["tanggal_harga"].map(P.parse_date)
    d["tanggal_harga_bersih"] = pd.to_datetime(parsed.map(lambda p: p.value))
    d["aturan_tanggal"] = parsed.map(lambda p: p.rule)
    d["harga_per_satuan_bersih"] = d["harga_per_satuan"].map(P.parse_price)
    d["ketersediaan_bersih"] = d["ketersediaan"].map(P.parse_availability)
    d["satuan_harga_bersih"] = d["satuan_harga"].map(P.canonical_unit)
    for code, mask, det in [
        ("tanggal_tidak_terbaca", d["tanggal_harga_bersih"].isna(), "tanggal kosong/tidak dikenali"),
        ("satuan_harga_tidak_dikenal", d["satuan_harga_bersih"].isna(), "satuan_harga kosong/tidak dikenal"),
    ]:
        for _, row in d[mask].iterrows():
            rec.flag(sheet, row.baris_excel, f"{row.id_toko}/{row.id_bahan}", code, det, "baris dikeluarkan" if code.startswith("tanggal") else "harga baku kosong")
    rec.note(sheet, "harga_teks_diparse", d["harga_per_satuan"].map(lambda v: isinstance(v, str) and not P.is_blank(v)).sum(),
             "'Rp 55.000', 'Rp55,000', '55rb', '55000.00' -> angka Rupiah")
    zero = d["harga_per_satuan"].astype(str).str.strip().isin(["0", "0.0", "0.00"])
    rec.note(sheet, "harga_nol_jadi_kosong", zero.sum(), "harga 0 diperlakukan tidak diketahui, bukan gratis")
    rec.note(sheet, "harga_kosong_tetap_kosong", (d["harga_per_satuan_bersih"].isna() & ~zero).sum(), "'-', 'N/a', kosong -> NaN (tidak diisi 0)")
    rec.note(sheet, "ketersediaan_diseragamkan", d["ketersediaan_bersih"].notna().sum(), "ada/ready/Y/tersedia -> tersedia; limited/sedikit -> terbatas; N/kosong/out of stock -> habis")
    rec.note(sheet, "ketersediaan_tidak_diketahui", d["ketersediaan_bersih"].isna().sum(), "'?', 'N/a', kosong -> NaN")
    rec.note(sheet, "tanggal_campuran_diparse", d["tanggal_harga_bersih"].notna().sum(),
             "serial Excel, YYYY-MM-DD, YYYY/MM/DD, DD/MM/YYYY, DD-MM-YYYY, DD Mon YYYY -> tanggal")
    rec.exclude(sheet, d[d["tanggal_harga_bersih"].isna()], "tanggal_tidak_terbaca")
    d = d[d["tanggal_harga_bersih"].notna()].copy()

    # --- audit tanggal ambigu: "03/02/2026" bisa 3 Feb (dipakai) atau 2 Mar.
    alt = d["tanggal_harga"].map(P.alternative_month_first)
    d["flag_tanggal_ambigu"] = alt.notna()
    grid = set(d["tanggal_harga_bersih"])
    alt_ts = pd.to_datetime(alt)
    alt_valid = alt_ts.notna() & alt_ts.isin(grid)
    for _, row in d[alt_valid].iterrows():
        rec.flag(sheet, row.baris_excel, f"{row.id_toko}/{row.id_bahan}", "tanggal_ambigu_tidak_terselesaikan",
                 f"{row.tanggal_harga!r}: bacaan bulan-hari juga ada di kalender penawaran", "dipakai hari-bulan; perlu cek")
    off_grid = d["tanggal_harga_bersih"].dt.day_of_week != 0
    for _, row in d[off_grid].iterrows():
        rec.flag(sheet, row.baris_excel, f"{row.id_toko}/{row.id_bahan}", "tanggal_bukan_senin",
                 f"{row.tanggal_harga!r} -> {row.tanggal_harga_bersih.date()}", "disimpan; cek pola mingguan")
    date_audit = {
        "baris_tanggal_angka_ambigu": int(d["flag_tanggal_ambigu"].sum()),
        "bacaan_alternatif_bulan_hari_jatuh_di_kalender_penawaran": int(alt_valid.sum()),
        "bacaan_alternatif_jatuh_hari_senin": int((alt_ts.dt.day_of_week == 0).sum()),
        "tanggal_terpakai_bukan_senin": int(off_grid.sum()),
        "jumlah_tanggal_unik": int(d["tanggal_harga_bersih"].nunique()),
        "aturan_tanggal": d["aturan_tanggal"].value_counts().to_dict(),
    }

    # --- konversi ke harga per satuan baku
    base = katalog.set_index("id_bahan")["satuan_baku"]
    d["satuan_baku"] = d["id_bahan"].map(base)
    ok_conv, _ = E.approved_conversions(konversi)
    special = {(r.id_bahan, P.canonical_unit(r.dari_satuan), P.canonical_unit(r.ke_satuan)): float(r.faktor_num)
               for r in ok_conv.itertuples()}
    factors, sources = [], []
    for su, sb, ib in zip(d["satuan_harga_bersih"], d["satuan_baku"], d["id_bahan"]):
        f = P.conversion_factor(su, sb) if su and sb else None
        src = "satuan_standar" if f is not None else None
        if f is None and (ib, su, sb) in special:
            f, src = special[(ib, su, sb)], "konversi_khusus_disetujui"
        factors.append(f)
        sources.append(src)
    d["faktor_ke_satuan_baku"] = factors  # 1 satuan_harga = faktor x satuan_baku
    d["sumber_faktor_konversi"] = sources
    d["harga_per_satuan_baku"] = d["harga_per_satuan_bersih"] / d["faktor_ke_satuan_baku"]
    bad_conv = d[d["faktor_ke_satuan_baku"].isna() & d["satuan_harga_bersih"].notna() & d["satuan_baku"].notna()]
    for (ib, su, sb), g in bad_conv.groupby(["id_bahan", "satuan_harga_bersih", "satuan_baku"]):
        rec.flag(sheet, f"{len(g)} baris", f"{ib}", "konversi_tidak_sah",
                 f"harga per {su} tidak bisa dikonversi ke {sb} tanpa data berat/isi kemasan",
                 "harga asli disimpan; harga_per_satuan_baku kosong. Isi config/konversi_khusus.csv bila ada sumber resmi")

    # --- relasi
    for col, ref, name in [("id_bahan", set(katalog.id_bahan), "katalog"), ("id_toko", set(toko.id_toko), "toko")]:
        bad = d[~d[col].isin(ref)]
        for _, row in bad.iterrows():
            rec.flag(sheet, row.baris_excel, f"{row.id_toko}/{row.id_bahan}", f"relasi_putus_{name}", f"{col} tidak dikenal", "dikeluarkan")
        rec.exclude(sheet, bad, f"relasi_putus_{name}")
        d = d[d[col].isin(ref)]

    # --- duplikat: kunci = (id_toko, id_bahan, tanggal_harga). Riwayat tanggal berbeda TIDAK dihapus.
    d = d.rename(columns={"tanggal_harga_bersih": "tanggal"})
    d, _ = _dedupe(d, ["id_toko", "id_bahan", "tanggal"], sheet, rec,
                   compare_cols=["harga_per_satuan_bersih", "ketersediaan_bersih", "satuan_harga_bersih"],
                   keep_rows_col="baris_excel")

    # --- harga habis tapi ada harga / tersedia tapi harga hilang
    habis_harga = d[(d["ketersediaan_bersih"] == "habis") & d["harga_per_satuan_bersih"].notna()]
    for _, row in habis_harga.iterrows():
        rec.flag(sheet, row.baris_excel, f"{row.id_toko}/{row.id_bahan}/{row.tanggal.date()}", "habis_tapi_ada_harga", "", "harga disimpan, dicek")
    rec.note(sheet, "tersedia_tanpa_harga", ((d["ketersediaan_bersih"].isin(["tersedia", "terbatas"])) & d["harga_per_satuan_bersih"].isna()).sum(),
             "stok tersedia/terbatas tetapi harga tidak tercatat; harga tetap kosong")

    # --- outlier. Pakai harga per satuan baku; bila konversi tidak sah (telur, roti pita) pakai harga asli
    # karena satu deret toko-bahan memakai satuan harga yang sama. Deret bersatuan campur tanpa konversi sah dilewati.
    d = d.sort_values(["id_toko", "id_bahan", "tanggal"]).reset_index(drop=True)
    banding = harga_banding(d, harga="harga_per_satuan_bersih", satuan="satuan_harga_bersih")
    groups = [g.index.to_numpy() for _, g in d.groupby(["id_toko", "id_bahan"], sort=False)]
    d["rasio_ke_median_lokal"], d["jendela_outlier"] = outlier_ratio_dua_sisi(banding, groups)
    d["flag_outlier_harga"] = is_outlier(d["rasio_ke_median_lokal"])
    d["rasio_ke_median_kausal"] = outlier_ratio_kausal(banding, [d["id_toko"], d["id_bahan"]])
    d["flag_outlier_kausal"] = is_outlier(d["rasio_ke_median_kausal"])
    for _, row in d[d["flag_outlier_harga"]].iterrows():
        rec.flag(sheet, row.baris_excel, f"{row.id_toko}/{row.id_bahan}/{row.tanggal.date()}", "harga_outlier",
                 f"harga={row.harga_per_satuan_bersih:,.0f}, rasio ke median lokal={row.rasio_ke_median_lokal:.2f}, jendela={row.jendela_outlier}",
                 "harga disimpan tetapi ditandai; tidak dipakai di statistik harga")

    d = d.rename(columns={"harga_per_satuan": "harga_sumber", "satuan_harga": "satuan_harga_sumber",
                          "ketersediaan": "ketersediaan_sumber", "tanggal_harga": "tanggal_sumber"})
    d["tanggal_sumber"] = d["tanggal_sumber"].astype(str)
    d["harga_sumber"] = d["harga_sumber"].astype(str)
    d = d.drop(columns=["nama_toko", "link_maps", "nama_toko_bersih", "link_bersih"])
    d["nama_toko"] = d["id_toko"].map(toko.set_index("id_toko")["nama_toko"])
    d["nama_bahan"] = d["id_bahan"].map(katalog.set_index("id_bahan")["nama_bahan"])
    d["sumber_data"] = SOURCE_SYNTHETIC
    d["is_dummy"] = True
    riwayat = d.rename(columns={"harga_per_satuan_bersih": "harga_per_satuan", "satuan_harga_bersih": "satuan_harga",
                                "ketersediaan_bersih": "ketersediaan", "tanggal": "tanggal_harga",
                                "baris_excel": "sumber_baris_excel"})
    riwayat["tanggal_harga"] = riwayat["tanggal_harga"].dt.date
    cols = ["id_toko", "nama_toko", "id_bahan", "nama_bahan", "tanggal_harga", "ketersediaan", "harga_per_satuan",
            "satuan_harga", "faktor_ke_satuan_baku", "sumber_faktor_konversi", "satuan_baku", "harga_per_satuan_baku",
            "flag_outlier_harga", "rasio_ke_median_lokal", "jendela_outlier", "flag_outlier_kausal",
            "rasio_ke_median_kausal", "harga_sumber", "tanggal_sumber", "aturan_tanggal", "flag_tanggal_ambigu",
            "sumber_data", "is_dummy", "sumber_baris_excel", "sumber_baris_excel_digabung"]
    riwayat = riwayat[cols].reset_index(drop=True)
    riwayat.attrs["audit_tanggal"] = date_audit
    return toko, riwayat


FALLBACK_NOTE = ("Harga dari observasi lebih lama karena harga di observasi terakhir {alasan}. "
                 "BUKAN harga terkini terverifikasi; harga lama tidak membuktikan stok tersedia hari ini.")


def penawaran_terkini(riwayat: pd.DataFrame) -> pd.DataFrame:
    """Satu baris per (id_toko, id_bahan): observasi terakhir + harga valid terakhir.

    * Kolom ``*_observasi_terakhir`` = apa yang dilaporkan di tanggal terakhir pasangan itu,
      termasuk ketersediaan. Ketersediaan HANYA diambil dari observasi ini.
    * ``harga_per_satuan`` dkk = harga valid terakhir (tidak kosong, bukan outlier).
      Bila tanggalnya lebih lama dari observasi terakhir -> ``is_fallback_historis = True``.
    """
    keys = ["id_toko", "id_bahan"]
    r = riwayat.sort_values([*keys, "tanggal_harga"])
    obs = r.groupby(keys, as_index=False).tail(1)
    obs = obs[[*keys, "nama_toko", "nama_bahan", "tanggal_harga", "ketersediaan", "harga_per_satuan", "flag_outlier_harga",
               "jendela_outlier", "satuan_baku", "sumber_baris_excel", "sumber_data", "is_dummy"]].rename(columns={
        "tanggal_harga": "tanggal_observasi_terakhir", "ketersediaan": "ketersediaan_observasi_terakhir",
        "harga_per_satuan": "harga_observasi_terakhir", "flag_outlier_harga": "flag_outlier_observasi_terakhir",
        "jendela_outlier": "jendela_outlier_observasi_terakhir", "sumber_baris_excel": "sumber_baris_excel_observasi"})
    valid = r[r["harga_per_satuan"].notna() & ~r["flag_outlier_harga"].astype(bool)]
    vp = valid.groupby(keys, as_index=False).tail(1)[[*keys, "tanggal_harga", "harga_per_satuan", "satuan_harga",
                                                      "faktor_ke_satuan_baku", "harga_per_satuan_baku", "ketersediaan",
                                                      "sumber_baris_excel"]]
    vp = vp.rename(columns={"ketersediaan": "ketersediaan_saat_harga", "sumber_baris_excel": "sumber_baris_excel_harga"})
    out = obs.merge(vp, on=keys, how="left", validate="one_to_one")
    t_obs, t_price = pd.to_datetime(out["tanggal_observasi_terakhir"]), pd.to_datetime(out["tanggal_harga"])
    out["umur_harga_hari"] = (t_obs - t_price).dt.days.astype("Int64")
    no_price = out["tanggal_harga"].isna()
    fallback = ~no_price & (t_price < t_obs)
    status = np.select(
        [no_price, fallback & out["flag_outlier_observasi_terakhir"].astype(bool), fallback],
        ["TIDAK_ADA_HARGA_VALID", "FALLBACK_HISTORIS_OUTLIER", "FALLBACK_HISTORIS_HARGA_KOSONG"],
        default="TERBARU_VALID")
    out["status_harga"] = status
    out["is_fallback_historis"] = fallback
    out["catatan_harga"] = np.select(
        [out["status_harga"] == "FALLBACK_HISTORIS_OUTLIER", out["status_harga"] == "FALLBACK_HISTORIS_HARGA_KOSONG",
         no_price],
        [FALLBACK_NOTE.format(alasan="ditandai outlier"), FALLBACK_NOTE.format(alasan="kosong"),
         "Tidak ada harga valid di seluruh riwayat pasangan ini."], default=None)
    cols = [*keys, "nama_toko", "nama_bahan", "tanggal_observasi_terakhir", "ketersediaan_observasi_terakhir",
            "harga_observasi_terakhir", "flag_outlier_observasi_terakhir", "jendela_outlier_observasi_terakhir",
            "status_harga", "is_fallback_historis", "tanggal_harga", "umur_harga_hari", "harga_per_satuan",
            "satuan_harga", "faktor_ke_satuan_baku", "harga_per_satuan_baku", "satuan_baku", "ketersediaan_saat_harga",
            "catatan_harga", "sumber_baris_excel_observasi", "sumber_baris_excel_harga", "sumber_data", "is_dummy"]
    return out[cols].sort_values(keys).reset_index(drop=True)


# ======================================================================= intent + kasus uji
def clean_intent(df: pd.DataFrame, rec: _Recorder) -> pd.DataFrame:
    sheet = SHEETS["intent"]
    d = df.drop(columns=DROP_COLUMNS, errors="ignore").copy()
    raw_label = d["label"].copy()
    d["label"] = d["label"].map(P.normalize_label)
    rec.note(sheet, "label_diseragamkan", (raw_label.astype(str) != d["label"].astype(str)).sum(),
             "huruf besar, spasi, spasi di akhir -> snake_case kecil (isi label tidak diubah)")
    bad = d[~d["label"].isin(INTENT_LABELS)]
    for _, row in bad.iterrows():
        rec.flag(sheet, row.baris_excel, row.text, "label_tidak_dikenal", f"label={row.label!r}", "dikeluarkan")
    rec.exclude(sheet, bad, "label_tidak_dikenal")
    d = d[d["label"].isin(INTENT_LABELS)]
    d["text"] = d["text"].map(lambda t: None if P.is_blank(t) else str(t).strip())
    blank = d["text"].isna()
    rec.exclude(sheet, d[blank], "teks_kosong")
    d = d[~blank]
    d["is_synthetic"] = d["is_synthetic"].map(P.parse_bool).fillna(True)
    d, _ = _dedupe(d, ["text"], sheet, rec, compare_cols=["label"])
    d = d.rename(columns={"baris_excel": "sumber_baris_excel"})
    return d[["text", "label", "source", "is_synthetic", "sumber_baris_excel", "sumber_baris_excel_digabung"]].reset_index(drop=True)


def check_kasus_uji(df: pd.DataFrame, rec: _Recorder, katalog: pd.DataFrame, resep: pd.DataFrame) -> pd.DataFrame:
    """Kasus uji TIDAK dibersihkan (kunci evaluasi). Hanya dicek relasinya. Semua 304 baris dipertahankan."""
    sheet = SHEETS["kasus_uji"]
    d = df.copy()
    for col, ref, name in [("expected_id_bahan", set(katalog.id_bahan), "katalog"), ("expected_recipe_id", set(resep.recipe_id), "resep")]:
        bad = d[d[col].notna() & ~d[col].isin(ref)]
        for _, row in bad.iterrows():
            rec.flag(sheet, row.baris_excel, row.case_id, f"relasi_putus_{name}", f"{col}={row[col]}", "dibiarkan (kunci evaluasi tidak diubah)")
    d["is_synthetic"] = True
    return d.rename(columns={"baris_excel": "sumber_baris_excel"})


# ======================================================================= util
def _mode_mixed_case(series: pd.Series) -> str | None:
    s = series.dropna()
    if s.empty:
        return None
    mixed = s[s.map(lambda t: not (t.isupper() or t.islower()))]
    return (mixed if not mixed.empty else s).mode().iloc[0]


def _dedupe(df, keys, sheet, rec, compare_cols, keep_rows_col="baris_excel"):
    """Hapus duplikat kunci yang nilainya sama; duplikat yang nilainya beda masuk review.

    Untuk duplikat yang identik, baris pertama dipertahankan dan semua nomor
    baris Excel sumber disimpan di kolom ``sumber_baris_excel_digabung``.
    Untuk duplikat yang bertentangan, baris pertama dipertahankan, baris lain
    TIDAK dipakai, dan semua baris dicatat di antrean review
    (``duplikat_bertentangan``). Nasib tiap baris dicatat di lineage.
    """
    dup_mask = df.duplicated(keys, keep=False)
    merged_rows = df[dup_mask].groupby(keys, dropna=False)[keep_rows_col].agg(lambda s: ",".join(map(str, s)))
    conflicts = 0
    for key, g in df[dup_mask].groupby(keys, dropna=False):
        conflict = g[compare_cols].astype(str).drop_duplicates().shape[0] > 1
        if conflict:
            conflicts += 1
            rec.flag(sheet, ",".join(map(str, g[keep_rows_col])), str(key), "duplikat_bertentangan",
                     g[compare_cols].astype(str).to_dict("records"), "baris pertama dipakai; perlu konfirmasi")
        rep = g[keep_rows_col].iloc[0]
        for v in g[keep_rows_col].iloc[1:]:
            rec.trace(sheet, v, STATUS_DUP_KONFLIK if conflict else STATUS_DUP_IDENTIK,
                      f"kunci {keys}={key}", representative=rep)
    n_drop = int(df.duplicated(keys).sum())
    rec.note(sheet, "duplikat_dihapus", n_drop, f"kunci {keys}: {n_drop} baris duplikat digabung ({conflicts} grup bertentangan)")
    out = df.drop_duplicates(keys, keep="first").copy()
    if len(merged_rows):
        idx = out.set_index(keys).index
        out["sumber_baris_excel_digabung"] = [merged_rows.get(k) for k in idx]
    else:
        out["sumber_baris_excel_digabung"] = None
    return out, n_drop


def build_lineage(raw: dict[str, pd.DataFrame], tables: dict[str, pd.DataFrame],
                  traced: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Nasib SETIAP baris data mentah + rekonsiliasi jumlah per sheet.

    Baris yang menjadi baris tabel bersih = DIPERTAHANKAN (dilihat dari
    ``sumber_baris_excel``). Sisanya harus tercatat di ``traced``; bila tidak,
    statusnya TIDAK_TERLACAK dan rekonsiliasi gagal.
    """
    key_to_sheet = {v: k for k, v in SHEETS.items()}
    tr = pd.DataFrame(traced, columns=["sheet", "baris_excel", "status", "alasan", "baris_excel_wakil"])
    frames, summary = [], []
    for sheet, table in SHEET_TABLE.items():
        rows = raw[key_to_sheet[sheet]]["baris_excel"].astype(int)
        kept = set(tables[table]["sumber_baris_excel"].astype(int))
        base = pd.DataFrame({"sheet": sheet, "baris_excel": rows})
        t = tr[tr["sheet"] == sheet].drop(columns="sheet")
        lin = base.merge(t, on="baris_excel", how="left")
        lin.loc[lin["baris_excel"].isin(kept), "status"] = STATUS_DIPERTAHANKAN
        lin["status"] = lin["status"].fillna("TIDAK_TERLACAK")
        lin["tabel_tujuan"] = table
        frames.append(lin)
        c = lin["status"].value_counts()
        excl = lin[lin["status"] == STATUS_KELUAR]["alasan"].value_counts()
        n_keluar = int(c.get(STATUS_KELUAR, 0))
        row = dict(sheet_mentah=sheet, tabel_bersih=table, baris_mentah=int(len(rows)),
                   dipertahankan=int(c.get(STATUS_DIPERTAHANKAN, 0)),
                   duplikat_identik_digabung=int(c.get(STATUS_DUP_IDENTIK, 0)),
                   duplikat_bertentangan_tidak_dipakai=int(c.get(STATUS_DUP_KONFLIK, 0)),
                   dikeluarkan=n_keluar,
                   alasan_dikeluarkan="; ".join(f"{k}={v}" for k, v in excl.items()) or "-",
                   tidak_terlacak=int(c.get("TIDAK_TERLACAK", 0)),
                   baris_tabel_bersih=int(len(tables[table])))
        row["selisih"] = row["baris_mentah"] - (row["dipertahankan"] + row["duplikat_identik_digabung"]
                                                + row["duplikat_bertentangan_tidak_dipakai"] + n_keluar)
        row["cocok"] = bool(row["selisih"] == 0 and row["tidak_terlacak"] == 0
                            and row["dipertahankan"] == row["baris_tabel_bersih"])
        summary.append(row)
    return pd.concat(frames, ignore_index=True), pd.DataFrame(summary)


# ======================================================================= main
def run(raw_path: Path, config_dir: Path, use_enrichment: bool = True) -> CleanResult:
    raw = load_raw(raw_path)
    cfg = E.load(config_dir)
    rec = _Recorder()
    katalog = clean_katalog(raw["katalog"], rec)
    resep = clean_resep(raw["resep"], rec)
    komposisi = clean_komposisi(raw["komposisi"], rec, katalog, resep)
    toko, riwayat = clean_penawaran(raw["penawaran"], rec, katalog, cfg["konversi_khusus"])
    terkini = penawaran_terkini(riwayat)
    intent = clean_intent(raw["intent"], rec)
    kasus = check_kasus_uji(raw["kasus_uji"], rec, katalog, resep)

    # --- enrichment referensi (dipisah dari cleaning; bisa dimatikan untuk membuktikan pemisahan)
    if use_enrichment:
        katalog, kat_missing = E.apply_katalog(katalog, cfg["enrichment_katalog"])
        toko, toko_missing = E.apply_toko(toko, cfg["enrichment_toko"])
        for i in kat_missing:
            rec.flag(SHEETS["katalog"], None, i, "kategori_tidak_ada", "id tidak ada di enrichment_katalog.csv", "kategori dibiarkan kosong")
        for i in toko_missing:
            rec.flag(SHEETS["penawaran"], None, i, "atribut_toko_tidak_ada", "id tidak ada di enrichment_toko.csv", "dibiarkan kosong")
    else:
        katalog, toko = E.without_enrichment_katalog(katalog), E.without_enrichment_toko(toko)
    katalog = katalog[["id_bahan", "nama_bahan", "alias_nama", "spesifikasi", "satuan_baku", "dimensi_satuan",
                       "kategori", "sumber_kategori", "sumber_data", "is_dummy", "sumber_baris_excel",
                       "sumber_baris_excel_digabung"]]
    toko = toko[["id_toko", "nama_toko", *E.TOKO_ATTR, "link_maps", "is_dummy_harga_stok", "label_data",
                 "n_baris_penawaran_mentah"]]

    tables = dict(katalog_bahan=katalog, resep_standar=resep, komposisi_resep=komposisi, toko=toko,
                  riwayat_penawaran=riwayat, penawaran_terkini=terkini, intent_berlabel=intent,
                  kasus_uji_draft=kasus)
    review = pd.DataFrame(rec.review, columns=["sheet", "baris_excel", "kunci", "kode_isu", "detail", "tindakan"])
    log = pd.DataFrame(rec.log, columns=["sheet", "kode_perubahan", "jumlah_baris", "detail"])
    lineage, rekon = build_lineage(raw, tables, rec.lineage)
    _, rejected_conv = E.approved_conversions(cfg["konversi_khusus"])
    qa = {
        "input": {"file": Path(raw_path).name, "sha256": file_sha256(raw_path),
                  "baris_mentah_per_sheet": {SHEETS[k]: int(len(v)) for k, v in raw.items()}},
        "output_baris": {k: int(len(v)) for k, v in tables.items()},
        "enrichment_dipakai": use_enrichment,
        "konfigurasi": E.provenance(config_dir),
        "konversi_khusus": {"dipakai": int(len(cfg["konversi_khusus"]) - len(rejected_conv)),
                            "diabaikan_belum_disetujui": int(len(rejected_conv))},
        "audit_tanggal": riwayat.attrs.get("audit_tanggal"),
        "rekonsiliasi_cocok_semua": bool(rekon["cocok"].all()),
        "penawaran_terkini_status_harga": terkini["status_harga"].value_counts().to_dict(),
    }
    return CleanResult(tables=tables, review=review, log=log, qa=qa, lineage=lineage, rekonsiliasi=rekon)
