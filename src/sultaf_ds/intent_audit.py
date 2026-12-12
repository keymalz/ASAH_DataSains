"""Audit dataset intent sintetis untuk tim Gen AI (AI-DATA). Hanya membaca; tidak melatih model apa pun.

Yang diukur: distribusi label, duplikat, label bertentangan, dan kemiripan antar-kalimat yang menandakan
bahwa kalimat berasal dari template yang sama (risiko kebocoran bila dipisah acak ke train/test).
Pemisahan yang disarankan memakai kelompok template, sehingga satu kelompok tidak terbelah antara train dan test.
"""

from __future__ import annotations

import re

import pandas as pd

MIN_CONTOH_EVAL = 100
MIN_INTENT = 4
MIN_PER_KELAS_EVAL = 10


def normalisasi(teks: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", str(teks).lower())).strip()


def kerangka(teks: str) -> str:
    """Kerangka template: angka jadi N, kata isi (bahan/menu) dibiarkan. Dua kalimat berkerangka sama ≈ satu template."""
    return re.sub(r"\d+", "N", normalisasi(teks))


def bentuk_kelompok(df: pd.DataFrame, kolom_teks: str = "text", kolom_label: str = "label") -> pd.Series:
    """Kelompok = label + dua kata pertama + kata terakhir tanpa angka. Heuristik, sengaja kasar dan deterministik."""
    def kunci(r):
        kata = kerangka(r[kolom_teks]).split()
        return f"{r[kolom_label]}|{' '.join(kata[:2])}|{kata[-1] if kata else ''}"
    return df.apply(kunci, axis=1)


def audit(df: pd.DataFrame, kolom_teks: str = "text", kolom_label: str = "label") -> dict:
    d = df.copy()
    d["_norm"] = d[kolom_teks].map(normalisasi)
    d["_kerangka"] = d[kolom_teks].map(kerangka)
    dup_persis = int(d.duplicated("_norm").sum())
    label_per_teks = d.groupby("_norm")[kolom_label].nunique()
    bertentangan = label_per_teks[label_per_teks > 1]
    kerangka_per_label = d.groupby("_kerangka")[kolom_label].nunique()
    kelompok = bentuk_kelompok(d, kolom_teks, kolom_label)
    jumlah = d[kolom_label].value_counts().to_dict()
    return {
        "n_baris": int(len(d)),
        "jumlah_label": jumlah,
        "n_label": len(jumlah),
        "label_di_bawah_ambang_eval": sorted(k for k, v in jumlah.items() if v < MIN_PER_KELAS_EVAL),
        "duplikat_persis": dup_persis,
        "teks_dengan_label_bertentangan": int(len(bertentangan)),
        "kerangka_unik": int(d["_kerangka"].nunique()),
        "kerangka_dengan_banyak_label": int((kerangka_per_label > 1).sum()),
        "kelompok_template": int(kelompok.nunique()),
        "rata_kalimat_per_kelompok": round(len(d) / max(kelompok.nunique(), 1), 2),
        "memenuhi_min_intent": len(jumlah) >= MIN_INTENT,
    }


def pisah_per_kelompok(df: pd.DataFrame, porsi_uji: float = 0.2, seed: int = 20261204,
                       kolom_teks: str = "text", kolom_label: str = "label") -> pd.DataFrame:
    """Tambah kolom ``bagian`` (latih/uji). Seluruh kelompok template masuk satu sisi; dipilih per label agar tiap
    kelas muncul di uji. Deterministik karena seed tetap."""
    d = df.copy()
    d["_kelompok"] = bentuk_kelompok(d, kolom_teks, kolom_label)
    d["bagian"] = "latih"
    for label, g in d.groupby(kolom_label):
        kel = g["_kelompok"].drop_duplicates().sample(frac=1.0, random_state=seed).tolist()
        target = max(1, round(len(g) * porsi_uji))
        diambil = 0
        uji = []
        for k in kel:
            if diambil >= target:
                break
            uji.append(k)
            diambil += int((g["_kelompok"] == k).sum())
        d.loc[d["_kelompok"].isin(uji) & (d[kolom_label] == label), "bagian"] = "uji"
    return d.drop(columns="_kelompok")


def kebocoran_antar_bagian(d: pd.DataFrame, kolom_teks: str = "text") -> dict:
    """Hitung kerangka template yang muncul di latih dan uji sekaligus (indikator kebocoran)."""
    kr = d[kolom_teks].map(kerangka)
    lat = set(kr[d["bagian"] == "latih"])
    uji = kr[d["bagian"] == "uji"]
    sama = uji.isin(lat)
    return {"n_uji": int(len(uji)), "uji_dengan_kerangka_sama_di_latih": int(sama.sum()),
            "persen": round(100.0 * sama.mean(), 1) if len(uji) else None}
