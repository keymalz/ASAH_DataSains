"""Lapisan data dashboard: muat, saring di tingkat item, lalu hitung ulang KPI dengan ``kpi``.

Tidak ada rumus KPI baru di sini; semua angka berasal dari fungsi di ``kpi.py``.

Definisi filter:
* tanggal  = tanggal ``waktu_permintaan`` (inklusif di kedua ujung);
* kategori / bahan = kategori atau ``id_bahan`` item;
* status / urgensi = nilai kolom ``status`` / ``urgensi`` item;
* supplier = ``id_toko_aktual`` (toko tempat item DIBELI). Item GAGAL dan PENDING tidak punya toko pembelian,
  jadi memilih supplier otomatis menyingkirkan item itu; pilihan "(toko tidak dicatat)" memunculkannya.
  Karena itu persentase pemenuhan di bawah filter supplier hanya menggambarkan item yang berhasil dibeli.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd

from . import kpi

BELUM_PENUH = ["PENDING", "TERBELI_SEBAGIAN", "GAGAL"]
KOLOM_TABEL = ["waktu_permintaan", "request_item_id", "nama_bahan", "kategori", "status", "kuantitas_diminta",
               "kuantitas_dibeli", "satuan_baku", "alasan_ketidakpenuhan"]


def muat_referensi(root: Path) -> dict:
    p = Path(root) / "data" / "processed"
    return {"katalog": pd.read_csv(p / "katalog_bahan.csv"), "toko": pd.read_csv(p / "toko.csv"),
            "komposisi": pd.read_csv(p / "komposisi_resep.csv"), "riwayat": pd.read_csv(p / "riwayat_penawaran.csv")}


def muat_simulasi(root: Path) -> pd.DataFrame:
    return siapkan(pd.read_csv(Path(root) / "data" / "simulation" / "histori_belanja_simulasi.csv"))


def siapkan(items: pd.DataFrame) -> pd.DataFrame:
    out = items.copy()
    out["waktu_permintaan"] = pd.to_datetime(out["waktu_permintaan"], format="ISO8601")
    for col in ["id_toko_aktual", "alasan_ketidakpenuhan", "nama_bahan", "kategori", "urgensi"]:
        if col not in out.columns:
            out[col] = None
    return out


TANPA_TOKO = "(toko tidak dicatat)"


def saring(items: pd.DataFrame, mulai: dt.date | None = None, selesai: dt.date | None = None,
           kategori: list[str] | None = None, bahan: list[str] | None = None,
           status: list[str] | None = None, urgensi: list[str] | None = None,
           toko: list[str] | None = None) -> pd.DataFrame:
    m = pd.Series(True, index=items.index)
    tanggal = items["waktu_permintaan"].dt.date
    if mulai:
        m &= tanggal >= mulai
    if selesai:
        m &= tanggal <= selesai
    if kategori:
        m &= items["kategori"].isin(kategori)
    if bahan:
        m &= items["id_bahan"].isin(bahan)
    if status:
        m &= items["status"].isin(status)
    if urgensi:
        m &= items["urgensi"].isin(urgensi)
    if toko:
        pilih = [x for x in toko if x != TANPA_TOKO]
        cocok = items["id_toko_aktual"].isin(pilih)
        if TANPA_TOKO in toko:
            cocok |= items["id_toko_aktual"].isna()
        m &= cocok
    return items[m].reset_index(drop=True)


def prioritas(items: pd.DataFrame, ref: dict, sampai: dt.date | None = None,
              kategori: list[str] | None = None, bahan: list[str] | None = None) -> pd.DataFrame:
    """Bahan prioritas memakai ATURAN di ``kpi.bahan_prioritas`` (bukan model prediksi).

    Pemenuhan dihitung dari ``items`` (sudah tersaring); ketersediaan toko dari 8 minggu penawaran
    terakhir sampai ``sampai``. Bahan yang tidak pernah diminta tetap muncul bila toko yang
    menyediakannya sedikit. ``kategori``/``bahan`` membatasi baris yang ditampilkan.
    """
    riwayat = ref["riwayat"]
    if sampai:
        riwayat = riwayat[pd.to_datetime(riwayat["tanggal_harga"]).dt.date <= sampai]
    if items.empty or riwayat.empty:
        return pd.DataFrame(columns=["id_bahan", "nama_bahan", "alasan"])
    out = kpi.bahan_prioritas(items, riwayat, ref["komposisi"], ref["katalog"])
    if kategori:
        out = out[out["kategori"].isin(kategori)]
    if bahan:
        out = out[out["id_bahan"].isin(bahan)]
    # Teks alasan dari kpi ditulis untuk histori simulasi penuh; sesuaikan untuk data tersaring.
    alasan = out["alasan"].str.replace("item simulasi tidak", "item tidak", regex=False)
    dipakai = out["n_resep_memakai"] > 0
    alasan = alasan.where(~dipakai, alasan.str.replace(
        "tidak muncul di permintaan simulasi (tidak dipakai resep)",
        "tidak ada item selesai pada data terpilih", regex=False))
    alasan = alasan.str.replace("permintaan simulasi (", "data permintaan (", regex=False)
    return out.assign(alasan=alasan).reset_index(drop=True)


def hitung(items: pd.DataFrame) -> dict:
    """KPI untuk item yang sudah disaring. Dataset kosong -> ``kosong=True`` dan tanpa angka."""
    if items.empty:
        return {"kosong": True}
    nama_bulan = items.assign(bulan=items["waktu_permintaan"].dt.strftime("%Y-%m"))
    per_bulan = kpi.pengeluaran_per(nama_bulan, "bulan").sort_values("bulan").reset_index(drop=True)
    belum = items[items["status"].isin(BELUM_PENUH)].sort_values("waktu_permintaan", ascending=False)
    return {
        "kosong": False,
        "ringkasan": kpi.ringkasan_pengeluaran(items),
        "per_bulan": per_bulan,
        "per_kategori": kpi.pengeluaran_per(items, "kategori"),
        "per_toko": kpi.pengeluaran_per(items, "id_toko_aktual"),
        "belum_penuh": belum[KOLOM_TABEL].reset_index(drop=True),
        "periode": (items["waktu_permintaan"].min().date(), items["waktu_permintaan"].max().date()),
    }


def analitik_bahan(items: pd.DataFrame) -> pd.DataFrame:
    """Satu baris per bahan: pengeluaran tercatat, pemenuhan, dan porsi item urgent. Tanpa item -> tabel kosong."""
    kolom = ["id_bahan", "nama_bahan", "kategori", "satuan_baku", "item_total", "item_selesai", "item_urgent",
             "pct_urgent", "item_terbeli", "total_pengeluaran_tercatat_idr", "cakupan_harga_pct",
             "pct_tidak_terpenuhi_penuh"]
    if items.empty:
        return pd.DataFrame(columns=kolom)
    dasar = items.groupby(["id_bahan", "nama_bahan", "kategori", "satuan_baku"], dropna=False).agg(
        item_total=("status", "size"),
        item_urgent=("urgensi", lambda s: int((s == "urgent").sum()))).reset_index()
    dasar["pct_urgent"] = (100 * dasar["item_urgent"] / dasar["item_total"]).round(1)
    uang = kpi.pengeluaran_per(items, "id_bahan")[["id_bahan", "total_pengeluaran_tercatat_idr", "item_terbeli",
                                                   "cakupan_harga_pct"]]
    pem = kpi.pemenuhan_per_bahan(items)[["id_bahan", "item_selesai", "pct_tidak_terpenuhi_penuh"]]
    out = dasar.merge(uang, on="id_bahan", how="left").merge(pem, on="id_bahan", how="left")
    return out[kolom].sort_values("total_pengeluaran_tercatat_idr", ascending=False, na_position="last") \
        .reset_index(drop=True)


def analitik_supplier(items: pd.DataFrame, toko: pd.DataFrame) -> pd.DataFrame:
    """Pengeluaran tercatat per toko tempat item dibeli. Toko tanpa nama di referensi tetap tampil dengan kodenya."""
    if items.empty:
        return pd.DataFrame()
    g = kpi.pengeluaran_per(items, "id_toko_aktual")
    if g.empty:
        return g
    nama = toko.set_index("id_toko")["nama_toko"]
    g.insert(1, "toko", g["id_toko_aktual"].map(nama).fillna(g["id_toko_aktual"]).fillna(TANPA_TOKO))
    return g


def tren_harga(items: pd.DataFrame, id_bahan: str) -> pd.DataFrame:
    """Harga aktual median per satuan baku per bulan untuk satu bahan, dari item yang harganya tercatat."""
    d = items[(items["id_bahan"] == id_bahan) & items["harga_aktual_per_satuan"].notna()]
    if d.empty:
        return pd.DataFrame(columns=["bulan", "harga_median_per_satuan", "n_item"])
    g = d.assign(bulan=d["waktu_permintaan"].dt.strftime("%Y-%m")).groupby("bulan").agg(
        harga_median_per_satuan=("harga_aktual_per_satuan", "median"), n_item=("status", "size")).reset_index()
    return g
