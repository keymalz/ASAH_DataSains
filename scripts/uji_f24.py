"""F24: pengaruh fitur harga minggu lalu pada Linear Regression, di tiga jendela validasi.

    .venv/Scripts/python scripts/uji_f24.py

Data SIMULASI. Hanya split ``train`` yang dimuat; split test tidak dibaca. Preprocessing sama dengan
eksperimen FR-09 milik Fariz (one-hot id_bahan, median + indikator untuk numerik, prediksi >= 0) dan
di-fit ulang pada data latih setiap jendela. File milik Fariz tidak diubah.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds.fr09_loader import muat_split  # noqa: E402

DATA = ROOT / "outputs" / "fr09" / "fr09_kuantitas_mingguan.csv"
OUT = ROOT / "reports" / "f24"
HARGA = "harga_median_penawaran_minggu_lalu"
RIWAYAT = ["lag_1", "lag_2", "rata2_4_minggu_sebelumnya"]
NUMERIK = [*RIWAYAT, HARGA, "bulan", "is_ramadan"]
LENGAN = {"lr_dengan_harga": NUMERIK, "lr_tanpa_harga": [c for c in NUMERIK if c != HARGA]}
BASELINE = "rata2_4_minggu"
JENDELA = [("2026-03-30", "2026-05-18"), ("2026-05-25", "2026-07-13"), ("2026-07-20", "2026-09-07")]
# angka audit pembanding yang diberikan pemilik pekerjaan: (baseline, dengan harga, tanpa harga)
AUDIT = [(0.775523, 0.939412, 0.986623), (0.775977, 0.751830, 0.751530), (0.623362, 0.638378, 0.596906)]
SEED, N_BOOT = 20261208, 5000


def model(numerik: list[str]) -> Pipeline:
    prep = ColumnTransformer([
        ("kategori", Pipeline([("onehot", OneHotEncoder(handle_unknown="ignore"))]), ["id_bahan"]),
        ("numerik", Pipeline([("imputer", SimpleImputer(strategy="median", add_indicator=True))]), numerik),
    ], remainder="drop")
    return Pipeline([("prep", prep), ("model", LinearRegression())])


def median_mae_relatif(d: pd.DataFrame, kolom: str) -> float:
    g = d.assign(err=(d["y"] - d[kolom]).abs()).groupby("id_bahan")
    return float((g["err"].mean() / g["y"].mean().clip(lower=1e-9)).median())


def selang(d: pd.DataFrame, a: str, b: str, rng) -> tuple[float, float, float]:
    """Rata-rata |error b| - |error a| dan selang 95% bootstrap dengan resampling per minggu."""
    selisih = ((d["y"] - d[b]).abs() - (d["y"] - d[a]).abs()).to_numpy()
    minggu = d["minggu"].to_numpy()
    idx = [np.flatnonzero(minggu == m) for m in np.unique(minggu)]
    boot = [selisih[np.concatenate([idx[i] for i in rng.integers(len(idx), size=len(idx))])].mean()
            for _ in range(N_BOOT)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(selisih.mean()), float(lo), float(hi)


def jalankan() -> tuple[pd.DataFrame, pd.DataFrame]:
    X, y, info = muat_split(DATA, "train")
    semua = pd.concat([X, info.drop(columns="id_bahan", errors="ignore") if "id_bahan" in X else info], axis=1)
    semua = semua.assign(y=y)
    semua = semua[semua[RIWAYAT].notna().all(axis=1)]
    tanggal = pd.to_datetime(semua["minggu"])
    rng = np.random.default_rng(SEED)
    skor, beda = [], []
    for (awal, akhir), audit in zip(JENDELA, AUDIT):
        latih = semua[tanggal < pd.Timestamp(awal)]
        val = semua[(tanggal >= pd.Timestamp(awal)) & (tanggal <= pd.Timestamp(akhir))].copy()
        val[BASELINE] = val["rata2_4_minggu_sebelumnya"]
        for nama, numerik in LENGAN.items():
            m = model(numerik).fit(latih[["id_bahan", *numerik]], latih["y"])
            val[nama] = np.maximum(m.predict(val[["id_bahan", *numerik]]), 0.0)
        jendela = f"{awal}..{akhir}"
        for nama, acuan in zip([BASELINE, *LENGAN], audit):
            hasil = median_mae_relatif(val, nama)
            skor.append(dict(jendela=jendela, prediktor=nama, n_latih=len(latih), n_validasi=len(val),
                             n_minggu=val["minggu"].nunique(), median_mae_relatif=round(hasil, 6),
                             angka_audit=acuan, selisih_dari_audit=round(hasil - acuan, 6)))
        for satuan, d in val.groupby("satuan_baku"):
            rata, lo, hi = selang(d, "lr_dengan_harga", "lr_tanpa_harga", rng)
            beda.append(dict(jendela=jendela, satuan_baku=satuan, n=len(d),
                             selisih_mae_tanpa_minus_dengan=round(rata, 2), ci95_bawah=round(lo, 2),
                             ci95_atas=round(hi, 2),
                             pembacaan=("tanpa harga lebih baik" if hi < 0 else
                                        "dengan harga lebih baik" if lo > 0 else "tidak bisa dibedakan")))
    label = "DATA SIMULASI - bukan data Sultaf"
    return pd.DataFrame(skor).assign(label_data=label), pd.DataFrame(beda).assign(label_data=label)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    skor, beda = jalankan()
    skor.to_csv(OUT / "f24_skor.csv", index=False, lineterminator="\n")
    beda.to_csv(OUT / "f24_selisih_mae.csv", index=False, lineterminator="\n")
    print(f"scikit-learn {sklearn.__version__}")
    print(skor.drop(columns="label_data").to_string(index=False))
    print(beda.drop(columns="label_data").to_string(index=False))


if __name__ == "__main__":
    main()
