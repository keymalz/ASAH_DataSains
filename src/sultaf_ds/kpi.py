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
    "pct_gagal": "item GAGAL / item_selesai x 100.",
    "pct_kuantitas_terpenuhi": "sum(kuantitas_dibeli) / sum(kuantitas_diminta) x 100 untuk item_selesai, "
                               "HANYA dihitung per bahan (satuan sama), tidak dijumlah lintas satuan.",
}


def _pct(num, den):
    return round(100.0 * num / den, 1) if den else None


def ringkasan_pengeluaran(items: pd.DataFrame) -> dict:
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
        "pct_gagal": _pct((done["status"] == "GAGAL").sum(), len(done)),
    }


def pengeluaran_per(items: pd.DataFrame, by: str) -> pd.DataFrame:
    """Pengeluaran tercatat dan cakupan harga per kelompok (kategori / toko)."""
    bought = items[items["status"].isin(TERBELI)].copy()
    bought["_priced"] = bought["harga_aktual_per_satuan"].notna()
    g = bought.groupby(by, dropna=False).agg(
        total_pengeluaran_tercatat_idr=("total_biaya_aktual", lambda s: float(s.sum())),  # NaN dilewati, bukan 0
        item_terbeli=("status", "size"),
        item_terbeli_dengan_harga=("_priced", "sum"),
    ).reset_index()
    # kelompok tanpa satu pun harga tercatat: total TIDAK diketahui (NaN), bukan Rp0
    g.loc[g["item_terbeli_dengan_harga"] == 0, "total_pengeluaran_tercatat_idr"] = np.nan
    g["cakupan_harga_pct"] = (100 * g["item_terbeli_dengan_harga"] / g["item_terbeli"]).round(1)
    total = g["total_pengeluaran_tercatat_idr"].sum()
    g["porsi_dari_total_tercatat_pct"] = (100 * g["total_pengeluaran_tercatat_idr"] / total).round(1) if total else np.nan
    return g.sort_values("total_pengeluaran_tercatat_idr", ascending=False, na_position="last").reset_index(drop=True)


def pemenuhan_per_bahan(items: pd.DataFrame) -> pd.DataFrame:
    done = items[items["status"].isin(SELESAI)]
    g = done.groupby(["id_bahan", "nama_bahan", "satuan_baku"], dropna=False).agg(
        item_selesai=("status", "size"),
        item_penuh=("status", lambda s: int((s == "TERBELI_PENUH").sum())),
        item_sebagian=("status", lambda s: int((s == "TERBELI_SEBAGIAN").sum())),
        item_gagal=("status", lambda s: int((s == "GAGAL").sum())),
        kuantitas_diminta=("kuantitas_diminta", "sum"),
        kuantitas_dibeli=("kuantitas_dibeli", "sum"),
    ).reset_index()
    g["pct_tidak_terpenuhi_penuh"] = (100 * (g["item_sebagian"] + g["item_gagal"]) / g["item_selesai"]).round(1)
    g["pct_gagal"] = (100 * g["item_gagal"] / g["item_selesai"]).round(1)
    g["pct_kuantitas_terpenuhi"] = (100 * g["kuantitas_dibeli"] / g["kuantitas_diminta"]).round(1)
    return g.sort_values(["pct_tidak_terpenuhi_penuh", "item_selesai"], ascending=[False, False]).reset_index(drop=True)


def ketersediaan_supplier(riwayat: pd.DataFrame, minggu_terakhir: int = 8) -> pd.DataFrame:
    """Indikator pasokan per bahan dari RIWAYAT PENAWARAN (bukan transaksi)."""
    r = riwayat.copy()
    r["tanggal_harga"] = pd.to_datetime(r["tanggal_harga"])
    last = r["tanggal_harga"].max()
    recent = r[r["tanggal_harga"] > last - pd.Timedelta(weeks=minggu_terakhir)]
    latest = r[r["tanggal_harga"] == last]
    a = recent.groupby("id_bahan").agg(
        n_toko_menawarkan=("id_toko", "nunique"),
        n_observasi=("id_toko", "size"),
        n_obs_tidak_tersedia=("ketersediaan", lambda s: int(s.isin(["habis", "terbatas"]).sum())),
    )
    a["pct_obs_habis_atau_terbatas"] = (100 * a["n_obs_tidak_tersedia"] / a["n_observasi"]).round(1)
    b = latest[latest["ketersediaan"] == "tersedia"].groupby("id_bahan")["id_toko"].nunique().rename("n_toko_tersedia_minggu_terakhir")
    out = a.join(b).fillna({"n_toko_tersedia_minggu_terakhir": 0}).reset_index()
    out["n_toko_tersedia_minggu_terakhir"] = out["n_toko_tersedia_minggu_terakhir"].astype(int)
    out["minggu_acuan_terakhir"] = last.date()
    return out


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
    for col in ["item_selesai", "n_toko_menawarkan", "n_observasi", "n_obs_tidak_tersedia"]:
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
