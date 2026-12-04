"""Evaluasi INDEPENDEN detektor outlier harga (Phase 2).

Masalah Phase 1: angka "104/104 label v1 tertangkap" adalah hasil in-sample.
Ambang (2,0 / 0,4) dan perbaikan kasus telur dibuat sambil melihat label v1,
sehingga angka itu optimistis. Modul ini menguji detektor yang SAMA pada data
yang tidak dipakai saat menyusun aturan:

1. ``seri_sintetis_baru``: deret harga mingguan yang dibangkitkan dari nol
   (seed ``SEED_INDEPENDEN``, belum pernah dipakai), lalu disuntik anomali
   dengan jenis dan besaran yang ditentukan di sini, termasuk anomali yang
   SENGAJA di bawah ambang (x1,5 dan x0,5) untuk menunjukkan batas detektor.
2. ``injeksi_ke_riwayat``: anomali disuntikkan ke deret riwayat bersih
   (baris non-outlier) dengan seed lain. Volatilitasnya realistis, tetapi
   deretnya sama dengan data pengembangan, jadi ini semi-independen.

Ground truth berasal dari injeksi, bukan dari v1.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import cleaning as C

SEED_INDEPENDEN = 73_421     # seri baru; tidak dipakai di tempat lain
SEED_INJEKSI_RIWAYAT = 73_422
JENIS_ANOMALI = {
    # nama: (pengali, apakah diharapkan tertangkap oleh ambang 2,0 / 0,4)
    "kali_10_salah_ketik_nol": (10.0, True),
    "bagi_10_kurang_nol": (0.1, True),
    "kali_3": (3.0, True),
    "kali_2_5": (2.5, True),
    "bagi_3": (1 / 3, True),
    "kali_1_5_di_bawah_ambang": (1.5, False),
    "bagi_2_di_bawah_ambang": (0.5, False),
}


def _seri_sintetis(rng: np.random.Generator, n_series: int, n_weeks: int) -> pd.DataFrame:
    rows = []
    for s in range(n_series):
        base = float(np.exp(rng.uniform(np.log(5_000), np.log(400_000))))
        vol = rng.uniform(0.02, 0.08)           # noise mingguan 2-8%
        drift = rng.normal(0, 0.002)            # tren pelan
        level = np.log(base)
        for w in range(n_weeks):
            level += drift + rng.normal(0, vol / 2)
            season = 0.08 if 11 <= w <= 15 else 0.0  # lonjakan musiman ala Ramadan (bukan anomali)
            price = float(np.exp(level + season + rng.normal(0, vol)))
            if rng.random() < 0.03:
                price = np.nan                  # harga tidak tercatat
            rows.append(dict(id_toko=f"S{s:03d}", id_bahan="X", minggu=w, harga=round(price, -1) if price == price else np.nan))
    return pd.DataFrame(rows)


def _suntik(df: pd.DataFrame, rng: np.random.Generator, rate: float, col: str = "harga") -> pd.DataFrame:
    d = df.copy()
    d["anomali"] = None
    cand = d.index[d[col].notna()].to_numpy()
    n = int(len(cand) * rate)
    pick = rng.choice(cand, size=n, replace=False)
    names = list(JENIS_ANOMALI)
    for i, idx in enumerate(pick):
        name = names[i % len(names)]
        d.loc[idx, col] = d.loc[idx, col] * JENIS_ANOMALI[name][0]
        d.loc[idx, "anomali"] = name
    # dua anomali berurutan (salah ketik berulang) di beberapa deret
    for key, g in list(d.groupby(["id_toko", "id_bahan"]))[: max(1, d.groupby(["id_toko", "id_bahan"]).ngroups // 20)]:
        idx = g.index[g[col].notna() & g["anomali"].isna()]
        if len(idx) > 10:
            for j in idx[5:7]:
                d.loc[j, col] = d.loc[j, col] * 10
                d.loc[j, "anomali"] = "kali_10_dua_berurutan"
    return d


def _deteksi(d: pd.DataFrame, col: str, order: str) -> pd.DataFrame:
    d = d.sort_values(["id_toko", "id_bahan", order]).reset_index(drop=True)
    groups = [g.index.to_numpy() for _, g in d.groupby(["id_toko", "id_bahan"], sort=False)]
    ratio, kind = C.outlier_ratio_dua_sisi(d[col], groups)
    d["pred_dua_sisi"] = C.is_outlier(ratio)
    d["jendela"] = kind
    d["pred_kausal"] = C.is_outlier(C.outlier_ratio_kausal(d[col], [d["id_toko"], d["id_bahan"]]))
    return d


def _metrik(d: pd.DataFrame, pred: str) -> pd.DataFrame:
    rows = []
    valid = d[d["harga"].notna()]
    truth = d["anomali"].notna()
    for name, g in d[truth].groupby("anomali"):
        expected = JENIS_ANOMALI.get(name, (10.0, True))[1]
        rows.append(dict(kelompok=name, diharapkan_tertangkap=expected, n=int(len(g)), tertangkap=int(g[pred].sum()),
                         recall_pct=round(100 * g[pred].mean(), 1)))
    for pos, g in d[truth & d["anomali"].map(lambda a: JENIS_ANOMALI.get(a, (0, True))[1])].groupby("jendela"):
        rows.append(dict(kelompok=f"posisi:{pos} (anomali yang diharapkan tertangkap)", diharapkan_tertangkap=True,
                         n=int(len(g)), tertangkap=int(g[pred].sum()), recall_pct=round(100 * g[pred].mean(), 1)))
    clean = valid[valid["anomali"].isna()]
    fp = int(clean[pred].sum())
    tp = int((truth & d[pred]).sum())
    rows.append(dict(kelompok="titik bersih (alarm palsu)", diharapkan_tertangkap=False, n=int(len(clean)),
                     tertangkap=fp, recall_pct=round(100 * fp / len(clean), 2) if len(clean) else None))
    rows.append(dict(kelompok="PRECISION semua flag", diharapkan_tertangkap=None, n=tp + fp, tertangkap=tp,
                     recall_pct=round(100 * tp / (tp + fp), 1) if tp + fp else None))
    return pd.DataFrame(rows)


def evaluasi_independen(riwayat: pd.DataFrame | None = None, n_series: int = 400, n_weeks: int = 53,
                        rate: float = 0.03) -> pd.DataFrame:
    """Kembalikan tabel metrik per skenario x varian detektor x kelompok anomali."""
    out = []
    rng = np.random.default_rng(SEED_INDEPENDEN)
    seri = _suntik(_seri_sintetis(rng, n_series, n_weeks), rng, rate)
    det = _deteksi(seri, "harga", "minggu")
    for pred, label in [("pred_dua_sisi", "dua_sisi (cleaning)"), ("pred_kausal", "kausal (fitur/real-time)")]:
        m = _metrik(det[["harga", "anomali", "jendela", pred]], pred)
        m.insert(0, "varian", label)
        m.insert(0, "skenario", "seri_sintetis_baru")
        out.append(m)
    if riwayat is not None:
        rng2 = np.random.default_rng(SEED_INJEKSI_RIWAYAT)
        base = riwayat[~riwayat["flag_outlier_harga"].astype(bool)].copy()
        base["harga"] = C.harga_banding(base)
        base = base[["id_toko", "id_bahan", "tanggal_harga", "harga"]]
        inj = _deteksi(_suntik(base, rng2, rate), "harga", "tanggal_harga")
        for pred, label in [("pred_dua_sisi", "dua_sisi (cleaning)"), ("pred_kausal", "kausal (fitur/real-time)")]:
            m = _metrik(inj[["harga", "anomali", "jendela", pred]], pred)
            m.insert(0, "varian", label)
            m.insert(0, "skenario", "injeksi_ke_riwayat_bersih")
            out.append(m)
    return pd.concat(out, ignore_index=True)


def sensitivitas_ambang(n_series: int = 400, n_weeks: int = 53, rate: float = 0.03) -> pd.DataFrame:
    """Recall/precision pada seri baru untuk beberapa pasangan ambang (detektor dua sisi)."""
    rng = np.random.default_rng(SEED_INDEPENDEN)
    seri = _suntik(_seri_sintetis(rng, n_series, n_weeks), rng, rate)
    d = seri.sort_values(["id_toko", "id_bahan", "minggu"]).reset_index(drop=True)
    groups = [g.index.to_numpy() for _, g in d.groupby(["id_toko", "id_bahan"], sort=False)]
    ratio, _ = C.outlier_ratio_dua_sisi(d["harga"], groups)
    truth = d["anomali"].notna()
    strong = d["anomali"].map(lambda a: JENIS_ANOMALI.get(a, (0, True))[1] if a else False)
    rows = []
    for hi, lo in [(1.5, 0.67), (2.0, 0.4), (3.0, 0.33)]:
        pred = (ratio > hi) | (ratio < lo)
        tp, fp = int((truth & pred).sum()), int((~truth & pred & d["harga"].notna()).sum())
        rows.append(dict(ambang_atas=hi, ambang_bawah=lo, dipakai_pipeline=(hi, lo) == (C.OUTLIER_HIGH, C.OUTLIER_LOW),
                         recall_semua_anomali_pct=round(100 * pred[truth].mean(), 1),
                         recall_anomali_besar_pct=round(100 * pred[strong].mean(), 1),
                         alarm_palsu=fp, precision_pct=round(100 * tp / (tp + fp), 1) if tp + fp else None))
    return pd.DataFrame(rows)
