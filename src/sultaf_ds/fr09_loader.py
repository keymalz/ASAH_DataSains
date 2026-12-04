"""Loader aman untuk dataset FR-09 (untuk eksperimen Fariz).

Tujuan: kolom yang BUKAN fitur (dihitung dari minggu target, atau kolom
administratif) tidak bisa ikut masuk training secara tidak sengaja.

    from sultaf_ds.fr09_loader import muat_split
    X_train, y_train, info_train = muat_split("outputs/fr09/fr09_kuantitas_mingguan.csv", "train")

``X`` hanya berisi kolom di ``FITUR_DIIZINKAN``. Meminta kolom lain -> ``ValueError``.
Baris ``dikecualikan_minggu_tidak_lengkap`` tidak pernah dikembalikan.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .outputs import FR09_BUKAN_FITUR, FR09_FITUR, FR09_TARGET

FITUR_DIIZINKAN: tuple[str, ...] = tuple(FR09_FITUR)
KOLOM_INFO = ("id_bahan", "minggu", "satuan_baku")   # untuk mengelompokkan metrik per satuan, bukan fitur numerik
SPLIT_SAH = ("train", "test")


def cek_fitur(kolom: list[str] | tuple[str, ...]) -> list[str]:
    """Kembalikan daftar kolom bila semuanya ada di allowlist; selain itu raise ValueError."""
    kolom = list(kolom)
    terlarang = [c for c in kolom if c not in FITUR_DIIZINKAN]
    if terlarang:
        alasan = {c: ("target" if c == FR09_TARGET else "bukan fitur (lihat fr09_spesifikasi.json)"
                      if c in FR09_BUKAN_FITUR else "tidak ada di allowlist") for c in terlarang}
        raise ValueError(f"Kolom tidak boleh dipakai sebagai fitur FR-09: {alasan}")
    return kolom


def muat_split(path: str | Path, split: str, fitur: list[str] | tuple[str, ...] = FITUR_DIIZINKAN
               ) -> tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    """Kembalikan (X, y, info) untuk split 'train' atau 'test'."""
    if split not in SPLIT_SAH:
        raise ValueError(f"split harus salah satu dari {SPLIT_SAH}, bukan {split!r}")
    fitur = cek_fitur(fitur)
    df = pd.read_csv(path)
    hilang = [c for c in [*fitur, FR09_TARGET, "split", *KOLOM_INFO] if c not in df.columns]
    if hilang:
        raise ValueError(f"Dataset FR-09 kekurangan kolom {hilang}")
    d = df[df["split"] == split].reset_index(drop=True)
    if "minggu_lengkap" in d.columns and not d["minggu_lengkap"].astype(bool).all():
        raise ValueError("Ada minggu tidak lengkap di split train/test; dataset tidak sesuai spesifikasi")
    return d[fitur].copy(), d[FR09_TARGET].copy(), d[list(KOLOM_INFO)].copy()
