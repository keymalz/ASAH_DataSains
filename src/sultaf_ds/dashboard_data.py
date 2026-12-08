"""Lapisan data dashboard: muat, saring di tingkat item, lalu hitung ulang KPI dengan ``kpi``.

Tidak ada rumus KPI baru di sini; semua angka berasal dari fungsi di ``kpi.py``.

Definisi filter:
* tanggal  = tanggal ``waktu_permintaan`` (inklusif di kedua ujung);
* kategori / bahan = kategori atau ``id_bahan`` item;
* filter toko sengaja TIDAK disediakan: item GAGAL tidak punya toko pembelian, sehingga persentase
  pemenuhan per toko akan menyesatkan. Pengeluaran per toko tetap ditampilkan sebagai rincian.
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
    for col in ["id_toko_aktual", "alasan_ketidakpenuhan", "nama_bahan", "kategori"]:
        if col not in out.columns:
            out[col] = None
    return out


def saring(items: pd.DataFrame, mulai: dt.date | None = None, selesai: dt.date | None = None,
           kategori: list[str] | None = None, bahan: list[str] | None = None) -> pd.DataFrame:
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
