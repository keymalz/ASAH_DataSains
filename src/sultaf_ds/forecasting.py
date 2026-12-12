"""Evaluasi dan prediksi PERMINTAAN belanja mingguan per bahan (FR-09, FR-19, F23-F26, F27).

Target = kuantitas yang DIMINTA koki per minggu (bukan stok gudang, bukan pemakaian, bukan stok habis).
Data = SIMULASI, sehingga angka di sini hanya menunjukkan seberapa baik metode meniru simulator.

Aturan metodologi:
* pembagian berdasarkan waktu, tanpa acak; test = 20% minggu lengkap terakhir (sudah ditandai di dataset);
* preprocessing (one-hot, imputasi median) hanya di-fit pada data latih setiap tahap;
* pemilihan metode memakai validasi bergulir DI DALAM train; test dipakai sekali untuk pelaporan;
* MAE dan RMSE dilaporkan per satuan baku (g, ml, butir, lembar); tidak dirata-rata lintas satuan.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeRegressor

from .fr09_loader import muat_split

HARGA = "harga_median_penawaran_minggu_lalu"
RIWAYAT = ["lag_1", "lag_2", "rata2_4_minggu_sebelumnya"]
NUMERIK = [*RIWAYAT, HARGA, "bulan", "is_ramadan"]
NUMERIK_TANPA_HARGA = [c for c in NUMERIK if c != HARGA]
PANJANG_JENDELA = 8          # minggu per jendela validasi
JUMLAH_JENDELA = 3
GRID_DT = {"max_depth": [2, 3, 4, 5, 6, 8, None], "min_samples_leaf": [1, 2, 5, 10, 20],
           "min_samples_split": [2, 5, 10]}
METODE_PRODUKSI = {"naif_minggu_lalu": "lag_1", "rata2_4_minggu": "rata2_4_minggu_sebelumnya"}
NAMA_PREDIKTOR = {
    "naif_minggu_lalu": "Baseline: sama dengan minggu lalu",
    "rata2_4_minggu": "Baseline: rata-rata 4 minggu",
    "linear_regression": "Linear Regression (fitur FR-09)",
    "linear_regression_tanpa_harga": "Linear Regression tanpa fitur harga (uji FR-19)",
    "decision_tree": "Decision Tree Regressor (dituning)",
}
LABEL = "DATA SIMULASI - bukan data Sultaf"


def buat_pipeline(model, numerik: list[str] = NUMERIK) -> Pipeline:
    prep = ColumnTransformer([
        ("kategori", Pipeline([("onehot", OneHotEncoder(handle_unknown="ignore"))]), ["id_bahan"]),
        ("numerik", Pipeline([("imputer", SimpleImputer(strategy="median", add_indicator=True))]), numerik),
    ], remainder="drop")
    return Pipeline([("prep", prep), ("model", model)])


def muat_dataset(path: str | Path) -> dict[str, pd.DataFrame]:
    """Dataset FR-09 -> {'train': df, 'test': df}; df berisi fitur, ``y``, ``minggu``, ``satuan_baku``.

    Baris tanpa riwayat 4 minggu (awal tiap deret) dibuang karena fitur lag-nya tidak ada;
    kekosongan harga TIDAK diubah jadi 0 (diimputasi median dari data latih di dalam pipeline).
    """
    hasil = {}
    for split in ("train", "test"):
        X, y, info = muat_split(path, split)
        d = pd.concat([X, info.drop(columns=[c for c in X.columns if c in info.columns])], axis=1).assign(y=y)
        d["minggu"] = pd.to_datetime(d["minggu"])
        hasil[split] = d[d[RIWAYAT].notna().all(axis=1)].reset_index(drop=True)
    return hasil


def jendela_validasi(train: pd.DataFrame) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Tiga jendela 8 minggu tanpa tumpang tindih di ujung train, dari yang tertua."""
    minggu = np.sort(train["minggu"].unique())
    n = PANJANG_JENDELA * JUMLAH_JENDELA
    if len(minggu) < n + 4:
        raise ValueError(f"Butuh minimal {n + 4} minggu train untuk validasi bergulir, ada {len(minggu)}")
    potong = minggu[-n:]
    return [(pd.Timestamp(potong[i]), pd.Timestamp(potong[i + PANJANG_JENDELA - 1]))
            for i in range(0, n, PANJANG_JENDELA)]


def median_mae_relatif(d: pd.DataFrame, kolom: str) -> float:
    """Median dari (MAE bahan / rata-rata target bahan). Skala-bebas, jadi bisa dirata-rata lintas satuan."""
    g = d.assign(err=(d["y"] - d[kolom]).abs()).groupby("id_bahan")
    return float((g["err"].mean() / g["y"].mean().clip(lower=1e-9)).median())


def metrik_per_satuan(d: pd.DataFrame, kolom: str) -> pd.DataFrame:
    baris = []
    for satuan, g in d.groupby("satuan_baku", sort=True):
        e = g["y"].to_numpy() - g[kolom].to_numpy()
        baris.append({"satuan_baku": satuan, "n": len(g), "MAE": float(np.mean(np.abs(e))),
                      "RMSE": float(np.sqrt(np.mean(e ** 2))), "rata2_target": float(g["y"].mean())})
    return pd.DataFrame(baris)


def prediksi_kandidat(latih: pd.DataFrame, uji: pd.DataFrame, params_dt: dict) -> pd.DataFrame:
    """Prediksi semua kandidat pada ``uji``; semua model di-fit hanya pada ``latih``."""
    out = uji.copy()
    out["naif_minggu_lalu"] = uji["lag_1"]
    out["rata2_4_minggu"] = uji["rata2_4_minggu_sebelumnya"]
    for nama, model, numerik in [
        ("linear_regression", LinearRegression(), NUMERIK),
        ("linear_regression_tanpa_harga", LinearRegression(), NUMERIK_TANPA_HARGA),
        ("decision_tree", DecisionTreeRegressor(random_state=42, **params_dt), NUMERIK),
    ]:
        m = buat_pipeline(model, numerik).fit(latih[["id_bahan", *numerik]], latih["y"])
        out[nama] = np.maximum(m.predict(uji[["id_bahan", *numerik]]), 0.0)   # permintaan tidak bisa negatif
    return out


def tuning_decision_tree(latih: pd.DataFrame, val: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """Grid sama dengan eksperimen Fariz; dinilai pada validasi (bukan test)."""
    baris = []
    for depth in GRID_DT["max_depth"]:
        for leaf in GRID_DT["min_samples_leaf"]:
            for split in GRID_DT["min_samples_split"]:
                m = buat_pipeline(DecisionTreeRegressor(random_state=42, max_depth=depth, min_samples_leaf=leaf,
                                                        min_samples_split=split))
                m.fit(latih[["id_bahan", *NUMERIK]], latih["y"])
                p = val.assign(p=np.maximum(m.predict(val[["id_bahan", *NUMERIK]]), 0.0))
                baris.append({"max_depth": depth, "min_samples_leaf": leaf, "min_samples_split": split,
                              "median_mae_relatif": median_mae_relatif(p, "p")})
    t = pd.DataFrame(baris).sort_values(["median_mae_relatif", "max_depth", "min_samples_leaf", "min_samples_split"],
                                        na_position="last").reset_index(drop=True)
    b = t.iloc[0]
    return ({"max_depth": None if pd.isna(b["max_depth"]) else int(b["max_depth"]),
             "min_samples_leaf": int(b["min_samples_leaf"]), "min_samples_split": int(b["min_samples_split"])}, t)


def evaluasi(path: str | Path) -> dict:
    """Jalankan seluruh evaluasi. Mengembalikan tabel validasi bergulir, metrik test, dan metode terpilih."""
    data = muat_dataset(path)
    train, test = data["train"], data["test"]
    jendela = jendela_validasi(train)
    awal_terakhir, akhir_terakhir = jendela[-1]
    fit_terakhir = train[train["minggu"] < awal_terakhir]
    val_terakhir = train[(train["minggu"] >= awal_terakhir) & (train["minggu"] <= akhir_terakhir)]
    params_dt, tuning = tuning_decision_tree(fit_terakhir, val_terakhir)

    skor = []
    for awal, akhir in jendela:
        latih = train[train["minggu"] < awal]
        val = train[(train["minggu"] >= awal) & (train["minggu"] <= akhir)]
        pred = prediksi_kandidat(latih, val, params_dt)
        for k in NAMA_PREDIKTOR:
            skor.append({"jendela": f"{awal.date()}..{akhir.date()}", "prediktor": k, "n_latih": len(latih),
                         "n_validasi": len(val), "median_mae_relatif": round(median_mae_relatif(pred, k), 6)})
    validasi = pd.DataFrame(skor)
    rata = validasi.groupby("prediktor")["median_mae_relatif"].mean().sort_values()
    terpilih = str(rata.index[0])

    pred_test = prediksi_kandidat(train, test, params_dt)
    metrik = pd.concat([metrik_per_satuan(pred_test, k).assign(prediktor=k) for k in NAMA_PREDIKTOR],
                       ignore_index=True)
    return {
        "validasi_bergulir": validasi,
        "rata_validasi": rata,
        "metrik_test": metrik[["prediktor", "satuan_baku", "n", "MAE", "RMSE", "rata2_target"]],
        "prediksi_test": pred_test,
        "tuning_dt": tuning,
        "params_dt": params_dt,
        "metode_terpilih": terpilih,
        "n_train": len(train), "n_test": len(test),
        "jendela": [(str(a.date()), str(b.date())) for a, b in jendela],
    }


def metode_produksi(hasil: dict) -> str:
    """Metode yang boleh dipasang di aplikasi: harus dapat dihitung tanpa model terlatih tersimpan.

    Bila pemenang validasi adalah model ML, keluaran produksi tetap rata-rata 4 minggu sampai
    model itu diserahkan beserta artefaknya. Kita tidak mengklaim model ML terpasang.
    """
    return hasil["metode_terpilih"] if hasil["metode_terpilih"] in METODE_PRODUKSI else "rata2_4_minggu"


STATUS_OK, STATUS_KURANG, STATUS_TANPA_RIWAYAT = "OK", "DATA_TIDAK_CUKUP", "TIDAK_ADA_RIWAYAT"


def prediksi_mingguan(dataset: str | Path, katalog: pd.DataFrame, metode: str = "rata2_4_minggu") -> pd.DataFrame:
    """Estimasi permintaan minggu berikutnya = rata-rata 4 minggu lengkap terakhir.

    Bahan tanpa 4 minggu lengkap berurutan TIDAK diestimasi (status ``DATA_TIDAK_CUKUP``), dan bahan
    di katalog yang tidak pernah muncul di histori diberi status ``TIDAK_ADA_RIWAYAT``. Tidak ada angka 0 palsu.
    """
    if metode != "rata2_4_minggu":
        raise ValueError(f"Metode produksi hanya 'rata2_4_minggu' (diminta {metode!r})")
    d = pd.read_csv(dataset, parse_dates=["minggu"])
    d = d[d["minggu_lengkap"].astype(bool)]
    terakhir = d["minggu"].max()
    target = terakhir + pd.Timedelta(weeks=1)
    jendela = d[d["minggu"] > terakhir - pd.Timedelta(weeks=4)]
    g = jendela.groupby("id_bahan")["target_kuantitas_diminta"].agg(["mean", "size"])
    ada = set(d["id_bahan"])
    baris = []
    for _, k in katalog.sort_values("id_bahan").iterrows():
        i = k["id_bahan"]
        ok = i in g.index and g.loc[i, "size"] == 4
        baris.append({
            "id_bahan": i, "nama_bahan": k["nama_bahan"], "minggu_target": target.date().isoformat(),
            "estimasi_kuantitas": round(float(g.loc[i, "mean"]), 1) if ok else None,
            "satuan": k["satuan_baku"], "metode": "rata_rata_4_minggu",
            "riwayat_dari": (terakhir - pd.Timedelta(weeks=3)).date().isoformat() if ok else None,
            "riwayat_sampai_minggu": terakhir.date().isoformat() if ok else None,
            "status": STATUS_OK if ok else (STATUS_KURANG if i in ada else STATUS_TANPA_RIWAYAT),
            "is_simulasi": True,
        })
    return pd.DataFrame(baris)
