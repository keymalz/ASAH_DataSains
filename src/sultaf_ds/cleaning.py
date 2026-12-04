"""Pipeline cleaning workbook mentah Sultaf -> tabel bersih + antrean review + statistik QA.

Workbook mentah hanya dibaca. Semua keputusan pembersihan dicatat sebagai
baris di ``review_queue`` (perlu dicek manusia) atau ``cleaning_log``
(perubahan otomatis yang aturannya jelas), lengkap dengan nomor baris Excel
sumber agar bisa dilacak.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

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
DROP_COLUMNS = ["Not_Useful_Column"]
SOURCE_SYNTHETIC = "SINTETIS_MENTAH (dataset_sintetis_sultaf_jogja_MENTAH.xlsx)"
INTENT_LABELS = {"buat_draft_belanja", "cek_harga", "cari_toko", "cek_ketersediaan",
                 "ubah_porsi", "tanya_resep", "di_luar_topik"}
# Rasio harga terhadap median deret toko-bahan di sekitarnya yang dianggap mencurigakan.
OUTLIER_HIGH, OUTLIER_LOW = 2.0, 0.4


@dataclass
class CleanResult:
    tables: dict[str, pd.DataFrame]
    review: pd.DataFrame
    log: pd.DataFrame
    qa: dict = field(default_factory=dict)


class _Recorder:
    def __init__(self) -> None:
        self.review: list[dict] = []
        self.log: list[dict] = []

    def flag(self, sheet, excel_row, key, code, detail, action):
        self.review.append(dict(sheet=sheet, baris_excel=excel_row, kunci=key, kode_isu=code,
                                detail=detail, tindakan=action))

    def note(self, sheet, code, n, detail):
        if n:
            self.log.append(dict(sheet=sheet, kode_perubahan=code, jumlah_baris=int(n), detail=detail))


def file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_raw(path: Path) -> dict[str, pd.DataFrame]:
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


def load_enrichment(config_dir: Path) -> dict[str, pd.DataFrame]:
    """Atribut yang TIDAK ada di workbook mentah (kategori bahan, tipe & alamat toko)."""
    return {
        "katalog": pd.read_csv(config_dir / "enrichment_katalog.csv", dtype=str),
        "toko": pd.read_csv(config_dir / "enrichment_toko.csv", dtype=str),
        "konversi": pd.read_csv(config_dir / "konversi_khusus.csv", dtype=str, comment="#"),
    }


# ======================================================================= katalog
def clean_katalog(df: pd.DataFrame, rec: _Recorder, enrich: pd.DataFrame) -> pd.DataFrame:
    sheet = SHEETS["katalog"]
    d = df.drop(columns=DROP_COLUMNS, errors="ignore").copy()
    d["id_bahan"] = d["id_bahan"].map(P.clean_text).str.upper()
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
    d = d.merge(enrich[["id_bahan", "kategori"]], on="id_bahan", how="left")
    for _, row in d[d["kategori"].isna()].iterrows():
        rec.flag(sheet, row.baris_excel, row.id_bahan, "kategori_tidak_ada", "id tidak ada di enrichment_katalog.csv", "kategori dibiarkan kosong")
    d["nama_key"] = d["nama_bahan"].map(P.match_key)
    d = d.rename(columns={"baris_excel": "sumber_baris_excel"})
    cols = ["id_bahan", "nama_bahan", "alias_nama", "spesifikasi", "satuan_baku", "dimensi_satuan",
            "kategori", "sumber_data", "is_dummy", "sumber_baris_excel"]
    return d[cols].sort_values("id_bahan").reset_index(drop=True)


# ======================================================================= resep
def clean_resep(df: pd.DataFrame, rec: _Recorder) -> pd.DataFrame:
    sheet = SHEETS["resep"]
    d = df.drop(columns=DROP_COLUMNS, errors="ignore").copy()
    d["recipe_id"] = d["recipe_id"].map(P.clean_text).str.upper()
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
              "sumber_baris_excel"]].sort_values("recipe_id").reset_index(drop=True)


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
        out = out[out[col].isin(ref)]
    out["is_dummy"] = True
    out = out.rename(columns={"baris_excel": "sumber_baris_excel"})
    return out.sort_values(["recipe_id", "id_bahan"]).reset_index(drop=True)


# ======================================================================= toko + penawaran
def clean_penawaran(df: pd.DataFrame, rec: _Recorder, katalog: pd.DataFrame, enrich_toko: pd.DataFrame,
                    konversi: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    sheet = SHEETS["penawaran"]
    d = df.drop(columns=DROP_COLUMNS, errors="ignore").copy()
    d["id_toko"] = d["id_toko"].map(P.clean_text).str.upper()
    d["id_bahan"] = d["id_bahan"].map(P.clean_text).str.upper()

    # --- master toko: satu nama & satu link per id, dipilih dari varian terbanyak setelah dirapikan
    d["nama_toko_bersih"] = d["nama_toko"].map(P.clean_text)
    d["link_bersih"] = d["link_maps"].map(P.clean_text)
    toko = (d.assign(nk=d["nama_toko_bersih"].map(P.match_key))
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
    toko = toko.merge(enrich_toko, on="id_toko", how="left")
    toko["is_dummy_harga_stok"] = True
    toko["label_data"] = "DATA DEMO: nama & alamat toko publik, harga/stok sintetis"
    toko = toko[["id_toko", "nama_toko", "tipe_toko", "alamat", "kecamatan", "kab_kota", "link_maps",
                 "sumber_alamat", "is_dummy_harga_stok", "label_data", "n_baris"]].rename(columns={"n_baris": "n_baris_penawaran_mentah"})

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
    d = d[d["tanggal_harga_bersih"].notna()].copy()

    # --- konversi ke harga per satuan baku
    base = katalog.set_index("id_bahan")["satuan_baku"]
    d["satuan_baku"] = d["id_bahan"].map(base)
    special = {(r.id_bahan, P.canonical_unit(r.dari_satuan), P.canonical_unit(r.ke_satuan)): float(r.faktor)
               for r in konversi.itertuples()} if len(konversi) else {}
    factors = []
    for su, sb, ib in zip(d["satuan_harga_bersih"], d["satuan_baku"], d["id_bahan"]):
        f = P.conversion_factor(su, sb) if su and sb else None
        if f is None and (ib, su, sb) in special:
            f = special[(ib, su, sb)]
        factors.append(f)
    d["faktor_ke_satuan_baku"] = factors  # 1 satuan_harga = faktor x satuan_baku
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

    # --- outlier: dibanding median deret toko-bahan (jendela 7 minggu, tanpa titik itu sendiri)
    d = d.sort_values(["id_toko", "id_bahan", "tanggal"]).reset_index(drop=True)
    d["rasio_ke_median_lokal"] = np.nan
    # pakai harga per satuan baku; bila konversi tidak sah (telur, roti pita) pakai harga asli
    # karena satu deret toko-bahan memakai satuan harga yang sama.
    d["_harga_banding"] = d["harga_per_satuan_baku"].fillna(d["harga_per_satuan_bersih"])
    for _, g in d.groupby(["id_toko", "id_bahan"]):
        if g["satuan_harga_bersih"].nunique() > 1 and g["faktor_ke_satuan_baku"].isna().any():
            continue  # satuan campur tanpa konversi sah: tidak dibandingkan
        s = g["_harga_banding"]
        lo, hi = g.index[0], g.index[-1]
        med = pd.Series([s.loc[max(lo, idx - 3):min(hi, idx + 3)].drop(idx).median() for idx in g.index], index=g.index)
        d.loc[g.index, "rasio_ke_median_lokal"] = s / med
    out_mask = (d["rasio_ke_median_lokal"] > OUTLIER_HIGH) | (d["rasio_ke_median_lokal"] < OUTLIER_LOW)
    d["flag_outlier_harga"] = out_mask
    d = d.drop(columns="_harga_banding")
    for _, row in d[out_mask].iterrows():
        rec.flag(sheet, row.baris_excel, f"{row.id_toko}/{row.id_bahan}/{row.tanggal.date()}", "harga_outlier",
                 f"harga={row.harga_per_satuan_bersih:,.0f}, rasio ke median lokal={row.rasio_ke_median_lokal:.2f}",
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
            "satuan_harga", "faktor_ke_satuan_baku", "satuan_baku", "harga_per_satuan_baku", "flag_outlier_harga",
            "rasio_ke_median_lokal", "harga_sumber", "tanggal_sumber", "aturan_tanggal", "sumber_data", "is_dummy",
            "sumber_baris_excel", "sumber_baris_excel_digabung"]
    return toko, riwayat[cols].reset_index(drop=True)


def penawaran_terkini(riwayat: pd.DataFrame) -> pd.DataFrame:
    """Baris terbaru yang bukan outlier per (id_toko, id_bahan). Riwayat lengkap tetap ada di riwayat_penawaran."""
    r = riwayat[~riwayat["flag_outlier_harga"].astype(bool)].sort_values("tanggal_harga")
    return r.groupby(["id_toko", "id_bahan"], as_index=False).tail(1).sort_values(["id_toko", "id_bahan"]).reset_index(drop=True)


# ======================================================================= intent + kasus uji
def clean_intent(df: pd.DataFrame, rec: _Recorder) -> pd.DataFrame:
    sheet = SHEETS["intent"]
    d = df.drop(columns=DROP_COLUMNS, errors="ignore").copy()
    raw_label = d["label"].copy()
    d["label"] = d["label"].map(P.normalize_label)
    rec.note(sheet, "label_diseragamkan", (raw_label.astype(str) != d["label"].astype(str)).sum(),
             "huruf besar, spasi, spasi di akhir -> snake_case kecil (isi label tidak diubah)")
    for _, row in d[~d["label"].isin(INTENT_LABELS)].iterrows():
        rec.flag(sheet, row.baris_excel, row.text, "label_tidak_dikenal", f"label={row.label!r}", "dikeluarkan")
    d = d[d["label"].isin(INTENT_LABELS)]
    d["text"] = d["text"].map(lambda t: None if P.is_blank(t) else str(t).strip())
    d["is_synthetic"] = d["is_synthetic"].map(P.parse_bool).fillna(True)
    d, _ = _dedupe(d, ["text"], sheet, rec, compare_cols=["label"])
    d = d.rename(columns={"baris_excel": "sumber_baris_excel"})
    return d[["text", "label", "source", "is_synthetic", "sumber_baris_excel"]].reset_index(drop=True)


def check_kasus_uji(df: pd.DataFrame, rec: _Recorder, katalog: pd.DataFrame, resep: pd.DataFrame) -> pd.DataFrame:
    """Kasus uji TIDAK dibersihkan (kunci evaluasi). Hanya dicek relasinya."""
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
    Untuk duplikat yang bertentangan, baris pertama dipertahankan dan semua
    baris dicatat di antrean review dengan kode ``duplikat_bertentangan``.
    """
    dup_mask = df.duplicated(keys, keep=False)
    merged_rows = df[dup_mask].groupby(keys, dropna=False)[keep_rows_col].agg(lambda s: ",".join(map(str, s)))
    conflicts = 0
    for key, g in df[dup_mask].groupby(keys, dropna=False):
        if g[compare_cols].astype(str).drop_duplicates().shape[0] > 1:
            conflicts += 1
            rec.flag(sheet, ",".join(map(str, g[keep_rows_col])), str(key), "duplikat_bertentangan",
                     g[compare_cols].astype(str).to_dict("records"), "baris pertama dipakai; perlu konfirmasi")
    n_drop = int(df.duplicated(keys).sum())
    rec.note(sheet, "duplikat_dihapus", n_drop - 0, f"kunci {keys}: {n_drop} baris duplikat digabung ({conflicts} grup bertentangan)")
    out = df.drop_duplicates(keys, keep="first").copy()
    if len(merged_rows):
        idx = out.set_index(keys).index
        out["sumber_baris_excel_digabung"] = [merged_rows.get(k) for k in idx]
    else:
        out["sumber_baris_excel_digabung"] = None
    return out, n_drop


# ======================================================================= main
def run(raw_path: Path, config_dir: Path) -> CleanResult:
    raw = load_raw(raw_path)
    enrich = load_enrichment(config_dir)
    rec = _Recorder()
    katalog = clean_katalog(raw["katalog"], rec, enrich["katalog"])
    resep = clean_resep(raw["resep"], rec)
    komposisi = clean_komposisi(raw["komposisi"], rec, katalog, resep)
    toko, riwayat = clean_penawaran(raw["penawaran"], rec, katalog, enrich["toko"], enrich["konversi"])
    terkini = penawaran_terkini(riwayat)
    intent = clean_intent(raw["intent"], rec)
    kasus = check_kasus_uji(raw["kasus_uji"], rec, katalog, resep)
    tables = dict(katalog_bahan=katalog, resep_standar=resep, komposisi_resep=komposisi, toko=toko,
                  riwayat_penawaran=riwayat, penawaran_terkini=terkini, intent_berlabel=intent,
                  kasus_uji_draft=kasus)
    review = pd.DataFrame(rec.review, columns=["sheet", "baris_excel", "kunci", "kode_isu", "detail", "tindakan"])
    log = pd.DataFrame(rec.log, columns=["sheet", "kode_perubahan", "jumlah_baris", "detail"])
    qa = {
        "input": {"file": Path(raw_path).name, "sha256": file_sha256(raw_path),
                  "baris_mentah_per_sheet": {SHEETS[k]: int(len(v)) for k, v in raw.items()}},
        "output_baris": {k: int(len(v)) for k, v in tables.items()},
    }
    return CleanResult(tables=tables, review=review, log=log, qa=qa)
