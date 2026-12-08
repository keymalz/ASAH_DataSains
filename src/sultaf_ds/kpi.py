"""Definisi metrik dashboard. Satu sumber kebenaran untuk notebook, output JSON, dan tes.

Semua fungsi menerima tabel item permintaan dengan kolom minimal:
``status, kuantitas_diminta, kuantitas_dibeli, harga_aktual_per_satuan,
total_biaya_aktual, id_bahan``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

SELESAI = ["TERBELI_PENUH", "TERBELI_SEBAGIAN", "GAGAL"]
TERBELI = ["TERBELI_PENUH", "TERBELI_SEBAGIAN"]

DEFINISI = {
    "total_pengeluaran_tercatat_idr": "Jumlah total_biaya_aktual dari item TERBELI yang harganya tercatat. "
                                      "Item tanpa harga TIDAK dihitung sebagai 0, sehingga angka ini batas bawah.",
    "item_terbeli": "Jumlah item berstatus TERBELI_PENUH atau TERBELI_SEBAGIAN.",
    "item_terbeli_dengan_harga": "Item terbeli yang harga_aktual_per_satuan tidak kosong.",
    "cakupan_harga_pct": "item_terbeli_dengan_harga / item_terbeli x 100. Di bawah 100% berarti rekap Rp belum lengkap.",
    "item_selesai": "Item berstatus TERBELI_PENUH, TERBELI_SEBAGIAN, atau GAGAL (PENDING tidak dihitung).",
    "pct_terpenuhi_penuh": "item TERBELI_PENUH / item_selesai x 100.",
    "pct_tidak_terpenuhi_penuh": "(item TERBELI_SEBAGIAN + GAGAL) / item_selesai x 100.",
    "pct_terbeli_sebagian": "item TERBELI_SEBAGIAN / item_selesai x 100.",
    "pct_gagal": "item GAGAL / item_selesai x 100. pct_terpenuhi_penuh + pct_terbeli_sebagian + pct_gagal = 100 (selisih pembulatan <= 0,1).",
    "pengeluaran_per_kelompok": "Sama dengan total_pengeluaran_tercatat_idr tetapi per kategori/toko/bulan. Kelompok tanpa satu pun harga "
                                "tercatat = kosong (tidak diketahui), BUKAN Rp0. porsi_dari_total_tercatat_pct memakai total kelompok yang diketahui.",
    "pct_obs_habis_atau_terbatas": "Observasi penawaran 8 minggu terakhir berstatus habis/terbatas / observasi yang statusnya DIKETAHUI x 100.",
    "n_toko_tersedia_minggu_terakhir": "Jumlah toko yang menandai bahan 'tersedia' pada tanggal penawaran terakhir. Ini klaim toko di "
                                       "data penawaran, bukan bukti stok saat belanja.",
    "pct_kuantitas_terpenuhi": "sum(kuantitas_dibeli) / sum(kuantitas_diminta) x 100 untuk item_selesai, "
                               "HANYA dihitung per bahan (satuan sama), tidak dijumlah lintas satuan.",
}


KOLOM_WAJIB = ["request_item_id", "status", "id_bahan", "satuan_baku", "kuantitas_diminta", "kuantitas_dibeli",
               "harga_aktual_per_satuan", "total_biaya_aktual"]
STATUS_SAH = {"TERBELI_PENUH", "TERBELI_SEBAGIAN", "GAGAL", "PENDING"}


class ItemDataError(ValueError):
    """Data item belanja melanggar aturan sehingga KPI akan salah bila tetap dihitung."""


def validasi_item(items: pd.DataFrame) -> pd.DataFrame:
    """Periksa tabel item sebelum KPI dihitung. Melempar ``ItemDataError`` bila ada pelanggaran.

    Aturan (semuanya mencegah angka KPI yang diam-diam salah):
    * kolom wajib ada; ``request_item_id`` unik (transaksi ganda = pengeluaran dobel);
    * status hanya TERBELI_PENUH / TERBELI_SEBAGIAN / GAGAL / PENDING;
    * kuantitas & harga tidak negatif; harga 0 dilarang (0 bukan "tidak diketahui", pakai kosong);
    * item TERBELI wajib punya ``kuantitas_dibeli`` > 0; GAGAL wajib 0; PENDING wajib kosong;
    * TERBELI_SEBAGIAN: 0 < dibeli < diminta;
    * harga tercatat => ``total_biaya_aktual`` terisi dan = harga x dibeli (toleransi Rp1);
    * satu ``id_bahan`` hanya satu ``satuan_baku`` (gram dan butir tidak boleh dijumlah).
    Mengembalikan ``items`` (tanpa diubah) bila lolos.
    """
    missing = [c for c in KOLOM_WAJIB if c not in items.columns]
    if missing:
        raise ItemDataError(f"kolom wajib tidak ada: {missing}")
    errs = []
    dup = items["request_item_id"].duplicated(keep=False)
    if dup.any():
        errs.append(f"request_item_id ganda: {sorted(items.loc[dup, 'request_item_id'].astype(str).unique())[:5]}")
    bad_status = ~items["status"].isin(STATUS_SAH)
    if bad_status.any():
        errs.append(f"status tidak dikenal: {sorted(items.loc[bad_status, 'status'].astype(str).unique())}")
    for col in ["kuantitas_diminta", "kuantitas_dibeli", "harga_aktual_per_satuan", "total_biaya_aktual"]:
        if (pd.to_numeric(items[col], errors="coerce") < 0).any():
            errs.append(f"{col} negatif")
    if (items["harga_aktual_per_satuan"] == 0).any():
        errs.append("harga_aktual_per_satuan = 0; harga yang belum diketahui harus kosong (NULL), bukan 0")
    bought = items["status"].isin(TERBELI)
    if (bought & ~(items["kuantitas_dibeli"] > 0)).any():
        errs.append("item TERBELI tanpa kuantitas_dibeli > 0")
    if ((items["status"] == "GAGAL") & (items["kuantitas_dibeli"] != 0)).any():
        errs.append("item GAGAL harus kuantitas_dibeli = 0")
    if ((items["status"] == "PENDING") & items["kuantitas_dibeli"].notna()).any():
        errs.append("item PENDING harus kuantitas_dibeli kosong (belum diketahui)")
    part = items["status"] == "TERBELI_SEBAGIAN"
    if (part & ~((items["kuantitas_dibeli"] > 0) & (items["kuantitas_dibeli"] < items["kuantitas_diminta"]))).any():
        errs.append("TERBELI_SEBAGIAN harus 0 < kuantitas_dibeli < kuantitas_diminta")
    priced = bought & items["harga_aktual_per_satuan"].notna()
    if (priced & items["total_biaya_aktual"].isna()).any():
        errs.append("harga tercatat tetapi total_biaya_aktual kosong")
    diff = (items["harga_aktual_per_satuan"] * items["kuantitas_dibeli"] - items["total_biaya_aktual"]).abs()
    if (priced & (diff > 1.0)).any():
        errs.append("total_biaya_aktual != harga x kuantitas_dibeli")
    if (~priced & items["total_biaya_aktual"].notna()).any():
        errs.append("total_biaya_aktual terisi tanpa harga / pada item yang tidak terbeli")
    units = items.groupby("id_bahan")["satuan_baku"].nunique()
    if (units > 1).any():
        errs.append(f"satuan campur untuk satu bahan (konversi dulu ke satuan baku): {units[units > 1].index.tolist()[:5]}")
    if errs:
        raise ItemDataError("; ".join(errs))
    return items


def _pct(num, den):
    return round(100.0 * num / den, 1) if den else None


def ringkasan_pengeluaran(items: pd.DataFrame) -> dict:
    validasi_item(items)
    bought = items[items["status"].isin(TERBELI)]
    priced = bought[bought["harga_aktual_per_satuan"].notna()]
    done = items[items["status"].isin(SELESAI)]
    return {
        "total_pengeluaran_tercatat_idr": float(priced["total_biaya_aktual"].sum()) if len(priced) else None,
        "item_total": int(len(items)),
        "item_pending": int((items["status"] == "PENDING").sum()),
        "item_selesai": int(len(done)),
        "item_terbeli": int(len(bought)),
        "item_terbeli_dengan_harga": int(len(priced)),
        "item_terbeli_tanpa_harga": int(len(bought) - len(priced)),
        "cakupan_harga_pct": _pct(len(priced), len(bought)),
        "pct_terpenuhi_penuh": _pct((done["status"] == "TERBELI_PENUH").sum(), len(done)),
        "pct_tidak_terpenuhi_penuh": _pct(done["status"].isin(["TERBELI_SEBAGIAN", "GAGAL"]).sum(), len(done)),
        "pct_terbeli_sebagian": _pct((done["status"] == "TERBELI_SEBAGIAN").sum(), len(done)),
        "pct_gagal": _pct((done["status"] == "GAGAL").sum(), len(done)),
    }


def pengeluaran_per(items: pd.DataFrame, by: str) -> pd.DataFrame:
    """Pengeluaran tercatat dan cakupan harga per kelompok (kategori / toko)."""
    validasi_item(items)
    bought = items[items["status"].isin(TERBELI)].copy()
    if bought.empty:
        return pd.DataFrame(columns=[by, "total_pengeluaran_tercatat_idr", "item_terbeli", "item_terbeli_dengan_harga",
                                     "cakupan_harga_pct", "porsi_dari_total_tercatat_pct"])
    bought["_priced"] = bought["harga_aktual_per_satuan"].notna()
    g = bought.groupby(by, dropna=False).agg(
        total_pengeluaran_tercatat_idr=("total_biaya_aktual", lambda s: float(s.sum())),  # NaN dilewati, bukan 0
        item_terbeli=("status", "size"),
        item_terbeli_dengan_harga=("_priced", "sum"),
    ).reset_index()
    # kelompok tanpa satu pun harga tercatat: total TIDAK diketahui (NaN), bukan Rp0
    g.loc[g["item_terbeli_dengan_harga"] == 0, "total_pengeluaran_tercatat_idr"] = np.nan
    g["cakupan_harga_pct"] = (100 * g["item_terbeli_dengan_harga"] / g["item_terbeli"]).round(1)
    total = g["total_pengeluaran_tercatat_idr"].sum()  # NaN dilewati
    g["porsi_dari_total_tercatat_pct"] = (100 * g["total_pengeluaran_tercatat_idr"] / total).round(1) if total > 0 else np.nan
    return g.sort_values("total_pengeluaran_tercatat_idr", ascending=False, na_position="last").reset_index(drop=True)


def pemenuhan_per_bahan(items: pd.DataFrame) -> pd.DataFrame:
    validasi_item(items)
    done = items[items["status"].isin(SELESAI)]
    if "nama_bahan" not in done.columns:
        done = done.assign(nama_bahan=None)
    g = done.groupby(["id_bahan", "nama_bahan", "satuan_baku"], dropna=False).agg(
        item_selesai=("status", "size"),
        item_penuh=("status", lambda s: int((s == "TERBELI_PENUH").sum())),
        item_sebagian=("status", lambda s: int((s == "TERBELI_SEBAGIAN").sum())),
        item_gagal=("status", lambda s: int((s == "GAGAL").sum())),
        kuantitas_diminta=("kuantitas_diminta", "sum"),
        kuantitas_dibeli=("kuantitas_dibeli", "sum"),
    ).reset_index()
    # tanpa item selesai (mis. semua PENDING) agg menghasilkan dtype teks; paksa numerik
    g = g.astype({c: "int64" for c in ["item_selesai", "item_penuh", "item_sebagian", "item_gagal"]})
    g = g.astype({c: "float64" for c in ["kuantitas_diminta", "kuantitas_dibeli"]})
    g["pct_tidak_terpenuhi_penuh"] = (100 * (g["item_sebagian"] + g["item_gagal"]) / g["item_selesai"]).round(1)
    g["pct_gagal"] = (100 * g["item_gagal"] / g["item_selesai"]).round(1)
    # pembagi 0 (mis. kuantitas_diminta 0) -> NaN, bukan inf
    g["pct_kuantitas_terpenuhi"] = (100 * g["kuantitas_dibeli"] / g["kuantitas_diminta"].where(g["kuantitas_diminta"] > 0)).round(1)
    return g.sort_values(["pct_tidak_terpenuhi_penuh", "item_selesai"], ascending=[False, False]).reset_index(drop=True)


def ketersediaan_supplier(riwayat: pd.DataFrame, minggu_terakhir: int = 8) -> pd.DataFrame:
    """Indikator pasokan per bahan dari RIWAYAT PENAWARAN (bukan transaksi).

    Pembagi ``pct_obs_habis_atau_terbatas`` = observasi yang status ketersediaannya
    DIKETAHUI. Status kosong ('?', N/a) tidak dihitung sebagai tersedia maupun habis
    (Phase 1 memasukkannya ke pembagi sehingga persentase sedikit terlalu rendah).
    """
    cols = ["id_bahan", "n_toko_menawarkan", "n_observasi", "n_obs_status_diketahui", "n_obs_status_tidak_diketahui",
            "n_obs_tidak_tersedia", "pct_obs_habis_atau_terbatas", "n_toko_tersedia_minggu_terakhir",
            "n_toko_status_tidak_diketahui_minggu_terakhir", "minggu_acuan_terakhir"]
    if riwayat.empty:
        return pd.DataFrame(columns=cols)
    r = riwayat.copy()
    r["tanggal_harga"] = pd.to_datetime(r["tanggal_harga"])
    last = r["tanggal_harga"].max()
    recent = r[r["tanggal_harga"] > last - pd.Timedelta(weeks=minggu_terakhir)]
    latest = r[r["tanggal_harga"] == last]
    a = recent.groupby("id_bahan").agg(
        n_toko_menawarkan=("id_toko", "nunique"),
        n_observasi=("id_toko", "size"),
        n_obs_status_diketahui=("ketersediaan", lambda s: int(s.notna().sum())),
        n_obs_tidak_tersedia=("ketersediaan", lambda s: int(s.isin(["habis", "terbatas"]).sum())),
    )
    a["n_obs_status_tidak_diketahui"] = a["n_observasi"] - a["n_obs_status_diketahui"]
    a["pct_obs_habis_atau_terbatas"] = (100 * a["n_obs_tidak_tersedia"]
                                        / a["n_obs_status_diketahui"].where(a["n_obs_status_diketahui"] > 0)).round(1)
    b = latest[latest["ketersediaan"] == "tersedia"].groupby("id_bahan")["id_toko"].nunique().rename("n_toko_tersedia_minggu_terakhir")
    c = latest[latest["ketersediaan"].isna()].groupby("id_bahan")["id_toko"].nunique().rename("n_toko_status_tidak_diketahui_minggu_terakhir")
    out = a.join(b).join(c).fillna({"n_toko_tersedia_minggu_terakhir": 0,
                                    "n_toko_status_tidak_diketahui_minggu_terakhir": 0}).reset_index()
    for col in ["n_toko_tersedia_minggu_terakhir", "n_toko_status_tidak_diketahui_minggu_terakhir"]:
        out[col] = out[col].astype(int)
    out["minggu_acuan_terakhir"] = last.date()
    return out[cols]


def bahan_prioritas(items: pd.DataFrame, riwayat: pd.DataFrame, komposisi: pd.DataFrame, katalog: pd.DataFrame,
                    ambang_tidak_penuh: float = 20.0, ambang_tidak_tersedia: float = 25.0,
                    min_toko: int = 2) -> pd.DataFrame:
    """Aturan transparan (bukan model) untuk bahan yang perlu dicek lebih awal / supplier cadangan.

    * ``siapkan_supplier_cadangan``: toko yang menandai *tersedia* di minggu
      penawaran terakhir <= ``min_toko``.
    * ``cek_ketersediaan_lebih_awal``: % item tidak terpenuhi penuh (simulasi)
      >= ``ambang_tidak_penuh`` ATAU % observasi habis/terbatas 8 minggu
      terakhir >= ``ambang_tidak_tersedia``.
    """
    ful = pemenuhan_per_bahan(items)[["id_bahan", "item_selesai", "pct_tidak_terpenuhi_penuh", "pct_gagal"]]
    sup = ketersediaan_supplier(riwayat)
    n_resep = komposisi.groupby("id_bahan")["recipe_id"].nunique().rename("n_resep_memakai")
    d = (katalog[["id_bahan", "nama_bahan", "kategori", "satuan_baku"]]
         .merge(ful, on="id_bahan", how="left").merge(sup, on="id_bahan", how="left")
         .merge(n_resep, on="id_bahan", how="left"))
    d["n_resep_memakai"] = d["n_resep_memakai"].fillna(0).astype(int)
    for col in ["item_selesai", "n_toko_menawarkan", "n_observasi", "n_obs_status_diketahui", "n_obs_status_tidak_diketahui",
                "n_obs_tidak_tersedia", "n_toko_status_tidak_diketahui_minggu_terakhir"]:
        d[col] = d[col].astype("Int64")  # hitungan: bilangan bulat, kosong = tidak ada data
    d["n_toko_tersedia_minggu_terakhir"] = d["n_toko_tersedia_minggu_terakhir"].fillna(0).astype(int)
    cadangan = d["n_toko_tersedia_minggu_terakhir"] <= min_toko
    cek = (d["pct_tidak_terpenuhi_penuh"] >= ambang_tidak_penuh) | (d["pct_obs_habis_atau_terbatas"] >= ambang_tidak_tersedia)
    d["siapkan_supplier_cadangan"] = cadangan
    d["cek_ketersediaan_lebih_awal"] = cek.fillna(False)
    reasons = []
    for r in d.itertuples():
        why = []
        if r.siapkan_supplier_cadangan:
            why.append("tidak ada toko berstatus 'tersedia' di minggu penawaran terakhir" if r.n_toko_tersedia_minggu_terakhir == 0
                       else f"hanya {r.n_toko_tersedia_minggu_terakhir} toko berstatus 'tersedia' di minggu penawaran terakhir")
            unknown = r.n_toko_status_tidak_diketahui_minggu_terakhir
            if pd.notna(unknown) and unknown > 0:
                why.append(f"{int(unknown)} toko statusnya tidak diketahui di minggu itu")
        if pd.isna(r.item_selesai):
            why.append("tidak muncul di permintaan simulasi (tidak dipakai resep)")
        if pd.notna(r.pct_tidak_terpenuhi_penuh) and r.pct_tidak_terpenuhi_penuh >= ambang_tidak_penuh:
            why.append(f"{r.pct_tidak_terpenuhi_penuh}% item simulasi tidak terpenuhi penuh")
        if pd.notna(r.pct_obs_habis_atau_terbatas) and r.pct_obs_habis_atau_terbatas >= ambang_tidak_tersedia:
            why.append(f"{r.pct_obs_habis_atau_terbatas}% penawaran 8 minggu terakhir habis/terbatas")
        reasons.append("; ".join(why) or None)
    d["alasan"] = reasons
    d["skor_prioritas"] = (d["siapkan_supplier_cadangan"].astype(int) * 2 + d["cek_ketersediaan_lebih_awal"].astype(int)
                           + d["n_resep_memakai"].clip(upper=5) / 5)
    d = d[d["siapkan_supplier_cadangan"] | d["cek_ketersediaan_lebih_awal"]]
    return d.sort_values(["skor_prioritas", "pct_tidak_terpenuhi_penuh"], ascending=False).reset_index(drop=True)
