"""Loader mandiri dataset FR-09 (tanpa dependensi ke repo DS). Butuh pandas.

    from muat_fr09 import muat_split
    X_tr, y_tr, info_tr = muat_split("01_dataset/fr09_kuantitas_mingguan.csv", "train")
    X_te, y_te, info_te = muat_split("01_dataset/fr09_kuantitas_mingguan.csv", "test")

X hanya berisi kolom allowlist. Meminta kolom lain -> ValueError.
Baris minggu tidak lengkap tidak pernah dikembalikan. Salinan dari data_science/src/sultaf_ds/fr09_loader.py.
"""

import pandas as pd

FITUR_DIIZINKAN = ('id_bahan', 'lag_1', 'lag_2', 'rata2_4_minggu_sebelumnya', 'harga_median_penawaran_minggu_lalu', 'bulan', 'is_ramadan')
TARGET = 'target_kuantitas_diminta'
KOLOM_INFO = ("id_bahan", "minggu", "satuan_baku")


def cek_fitur(kolom):
    kolom = list(kolom)
    terlarang = [c for c in kolom if c not in FITUR_DIIZINKAN]
    if terlarang:
        raise ValueError(f"Kolom tidak boleh dipakai sebagai fitur FR-09: {terlarang} (lihat 02_spesifikasi/fr09_spesifikasi.json)")
    return kolom


def muat_split(path, split, fitur=FITUR_DIIZINKAN):
    if split not in ("train", "test"):
        raise ValueError(f"split harus 'train' atau 'test', bukan {split!r}")
    fitur = cek_fitur(fitur)
    df = pd.read_csv(path)
    d = df[df["split"] == split].reset_index(drop=True)
    if not d["minggu_lengkap"].astype(bool).all():
        raise ValueError("Ada minggu tidak lengkap di split train/test")
    return d[fitur].copy(), d[TARGET].copy(), d[list(KOLOM_INFO)].copy()
