"""Keputusan Belanja: angka -> alasan -> baris pendukung -> usulan tindakan.

Angka berasal dari fungsi ``kpi``. ``items`` adalah item yang SUDAH disaring dashboard. Usulan tindakan
adalah aturan sederhana untuk dicek manusia, bukan prediksi model.
"""

from __future__ import annotations

import datetime as dt

import pandas as pd

from . import kpi

MINGGU = 8
KOLOM_ITEM = ["waktu_permintaan", "request_item_id", "nama_bahan", "status", "kuantitas_diminta",
              "kuantitas_dibeli", "satuan_baku", "harga_aktual_per_satuan", "total_biaya_aktual",
              "alasan_ketidakpenuhan"]


def _baris(items: pd.DataFrame) -> pd.DataFrame:
    return items.reindex(columns=KOLOM_ITEM).reset_index(drop=True)


def konsentrasi_pengeluaran(items: pd.DataFrame) -> pd.DataFrame:
    """Kategori diurutkan dari pengeluaran tercatat terbesar; kategori tanpa harga ada di bawah."""
    return kpi.pengeluaran_per(items, "kategori") if len(items) else pd.DataFrame()


def rincian_kategori(items: pd.DataFrame, kategori: str) -> dict:
    terbeli = items[(items["kategori"] == kategori) & items["status"].isin(kpi.TERBELI)]
    per_bahan = kpi.pengeluaran_per(terbeli, "nama_bahan")
    tanpa_harga = int(terbeli["harga_aktual_per_satuan"].isna().sum())
    # baris tanpa harga di atas: itu yang perlu dicari notanya
    urut = terbeli.assign(_ada=terbeli["harga_aktual_per_satuan"].notna()).sort_values(
        ["_ada", "total_biaya_aktual"], ascending=[True, False])
    tindakan = [f"Periksa nota kategori {kategori}, mulai dari bahan dengan pengeluaran terbesar."]
    if tanpa_harga:
        tindakan.insert(0, f"Lengkapi harga {tanpa_harga} item terbeli yang belum tercatat.")
    return {"per_bahan": per_bahan, "baris": _baris(urut), "item_terbeli": len(terbeli),
            "item_tanpa_harga": tanpa_harga, "tindakan": tindakan}


def sering_tidak_terpenuhi(items: pd.DataFrame) -> pd.DataFrame:
    """Bahan dengan kejadian sebagian/gagal, diurutkan dari JUMLAH kejadian (bukan persentase)."""
    kolom = ["id_bahan", "nama_bahan", "kejadian", "item_sebagian", "item_gagal", "item_selesai",
             "pct_tidak_terpenuhi_penuh"]
    if items.empty:
        return pd.DataFrame(columns=kolom)
    g = kpi.pemenuhan_per_bahan(items)
    g["kejadian"] = g["item_sebagian"] + g["item_gagal"]
    g = g[g["kejadian"] > 0].sort_values(["kejadian", "pct_tidak_terpenuhi_penuh", "nama_bahan"],
                                         ascending=[False, False, True])
    return g[kolom].reset_index(drop=True)


def rincian_bahan(items: pd.DataFrame, id_bahan: str) -> dict:
    d = items[(items["id_bahan"] == id_bahan) & items["status"].isin(["TERBELI_SEBAGIAN", "GAGAL"])]
    alasan = (d["alasan_ketidakpenuhan"].fillna("(alasan tidak dicatat)").value_counts()
              .rename_axis("alasan").reset_index(name="kejadian"))
    tindakan = []
    if len(d):
        utama = alasan.iloc[0]
        tindakan.append(f"Tanyakan penyebab '{utama['alasan']}' ({utama['kejadian']} dari {len(d)} kejadian) "
                        "ke staf belanja, lalu cek ketersediaan sebelum berangkat.")
    return {"alasan": alasan, "baris": _baris(d.sort_values("waktu_permintaan", ascending=False)),
            "tindakan": tindakan}


def _jendela(ref: dict, sampai: dt.date | None) -> pd.DataFrame:
    """Observasi penawaran pada jendela yang sama dengan ``kpi.ketersediaan_supplier``."""
    r = ref["riwayat"].assign(tanggal_harga=pd.to_datetime(ref["riwayat"]["tanggal_harga"]))
    if sampai:
        r = r[r["tanggal_harga"].dt.date <= sampai]
    if r.empty:
        return r
    return r[r["tanggal_harga"] > r["tanggal_harga"].max() - pd.Timedelta(weeks=MINGGU)]


def risiko_supplier(ref: dict, sampai: dt.date | None = None, kategori: list[str] | None = None,
                    bahan: list[str] | None = None) -> pd.DataFrame:
    """Bahan yang tokonya sedikit (<= 2 berstatus tersedia) atau sering habis/terbatas (>= 25%)."""
    jendela = _jendela(ref, sampai)
    if jendela.empty:
        return pd.DataFrame()
    s = kpi.ketersediaan_supplier(jendela, MINGGU)
    resep = ref["komposisi"].groupby("id_bahan")["recipe_id"].nunique().rename("n_resep")
    s = (s.merge(ref["katalog"][["id_bahan", "nama_bahan", "kategori"]], on="id_bahan")
         .merge(resep, on="id_bahan", how="left").fillna({"n_resep": 0}))
    s = s[(s["n_toko_tersedia_minggu_terakhir"] <= 2) | (s["pct_obs_habis_atau_terbatas"] >= 25)]
    if kategori:
        s = s[s["kategori"].isin(kategori)]
    if bahan:
        s = s[s["id_bahan"].isin(bahan)]
    return s.sort_values(["n_toko_tersedia_minggu_terakhir", "n_resep", "pct_obs_habis_atau_terbatas"],
                         ascending=[True, False, False]).reset_index(drop=True)


def rincian_supplier(ref: dict, id_bahan: str, sampai: dt.date | None = None) -> dict:
    jendela = _jendela(ref, sampai)
    d = jendela[jendela["id_bahan"] == id_bahan].sort_values(["tanggal_harga", "nama_toko"],
                                                             ascending=[False, True])
    baris = d[["tanggal_harga", "nama_toko", "ketersediaan", "harga_per_satuan", "satuan_harga"]]
    baris = baris.assign(tanggal_harga=baris["tanggal_harga"].dt.date,
                         ketersediaan=baris["ketersediaan"].fillna("tidak diketahui")).reset_index(drop=True)
    if d.empty:
        return {"baris": baris, "toko_tersedia": [], "tanggal_terakhir": None, "tindakan": []}
    terakhir = jendela["tanggal_harga"].max()
    tersedia = sorted(d.loc[(d["tanggal_harga"] == terakhir) & (d["ketersediaan"] == "tersedia"), "nama_toko"].unique())
    tindakan = ["Cek ketersediaan lebih awal; status di bawah adalah catatan historis, bukan stok hari ini."]
    if tersedia:
        # status sintetis: tulis sebagai kandidat yang harus dicek, bukan fakta tentang toko
        tindakan.append(f"Kandidat untuk dicek: {', '.join(tersedia)} (di data SINTETIS tercatat tersedia per "
                        f"{terakhir:%d/%m/%Y}; ketersediaan nyata belum diverifikasi).")
    if d["id_toko"].nunique() <= 2:
        tindakan.append("Data hanya mencatat sedikit toko untuk bahan ini; cari kandidat toko cadangan baru.")
    return {"baris": baris, "toko_tersedia": tersedia, "tanggal_terakhir": terakhir.date(), "tindakan": tindakan}
