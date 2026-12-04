"""Eksperimen FR-09: Linear Regression vs Decision Tree Regressor.

Run from this directory:
    python eksperimen_fr09.py

Data is synthetic/simulated. The test split is used only for final evaluation.
"""
from __future__ import annotations

from pathlib import Path
import json
import warnings

import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeRegressor

from muat_fr09 import muat_split

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "01_dataset" / "fr09_kuantitas_mingguan.csv"
BASELINE_PATH = ROOT / "02_spesifikasi" / "baseline_test.csv"
OUTPUT_DIR = ROOT / "hasil_eksperimen"

CAT_FEATURES = ["id_bahan"]
NUM_FEATURES = [
    "lag_1",
    "lag_2",
    "rata2_4_minggu_sebelumnya",
    "harga_median_penawaran_minggu_lalu",
    "bulan",
    "is_ramadan",
]
HISTORY_FEATURES = ["lag_1", "lag_2", "rata2_4_minggu_sebelumnya"]


def make_pipeline(model):
    # Semua preprocessing di-fit pada bagian training masing-masing.
    categorical = Pipeline(
        steps=[("onehot", OneHotEncoder(handle_unknown="ignore"))]
    )
    numeric = Pipeline(
        steps=[("imputer", SimpleImputer(strategy="median", add_indicator=True))]
    )
    prep = ColumnTransformer(
        transformers=[
            ("kategori", categorical, CAT_FEATURES),
            ("numerik", numeric, NUM_FEATURES),
        ],
        remainder="drop",
    )
    return Pipeline([("prep", prep), ("model", model)])


def ready_rows(X, y, info):
    # Tanpa riwayat minimum empat minggu, fitur lag belum tersedia.
    valid = X[HISTORY_FEATURES].notna().all(axis=1)
    return X.loc[valid].reset_index(drop=True), y.loc[valid].reset_index(drop=True), info.loc[valid].reset_index(drop=True)


def predict_nonnegative(model, X):
    # Kuantitas permintaan secara definisi tidak bisa negatif.
    return np.maximum(np.asarray(model.predict(X), dtype=float), 0.0)


def metrics_by_unit(y_true, y_pred, info):
    rows = []
    frame = pd.DataFrame(
        {
            "y_true": np.asarray(y_true, dtype=float),
            "y_pred": np.asarray(y_pred, dtype=float),
            "satuan_baku": info["satuan_baku"].to_numpy(),
            "id_bahan": info["id_bahan"].to_numpy(),
        }
    )
    for unit, group in frame.groupby("satuan_baku", sort=True):
        err = group["y_true"].to_numpy() - group["y_pred"].to_numpy()
        rows.append(
            {
                "satuan_baku": unit,
                "n": int(len(group)),
                "MAE": float(np.mean(np.abs(err))),
                "RMSE": float(np.sqrt(np.mean(err**2))),
                "rata2_target": float(group["y_true"].mean()),
            }
        )
    return pd.DataFrame(rows)


def median_item_relative_mae(y_true, y_pred, info):
    """Median MAE relatif per bahan: MAE bahan / rata-rata target bahan."""
    frame = pd.DataFrame(
        {
            "y_true": np.asarray(y_true, dtype=float),
            "y_pred": np.asarray(y_pred, dtype=float),
            "id_bahan": info["id_bahan"].to_numpy(),
        }
    )
    per_item = frame.groupby("id_bahan").apply(
        lambda g: np.mean(np.abs(g["y_true"] - g["y_pred"])) / max(np.mean(g["y_true"]), 1e-9),
        include_groups=False,
    )
    return float(per_item.median())


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    X_train_all, y_train_all, info_train_all = muat_split(str(DATA_PATH), "train")
    X_test_raw, y_test_raw, info_test_raw = muat_split(str(DATA_PATH), "test")

    # Validasi kronologis: delapan minggu paling akhir pada split train.
    weeks = pd.to_datetime(info_train_all["minggu"]).sort_values().unique()
    val_weeks = weeks[-8:]
    val_start = pd.Timestamp(val_weeks[0])
    train_mask = pd.to_datetime(info_train_all["minggu"]) < val_start
    val_mask = pd.to_datetime(info_train_all["minggu"]).isin(val_weeks)

    X_fit, y_fit, info_fit = ready_rows(
        X_train_all.loc[train_mask], y_train_all.loc[train_mask], info_train_all.loc[train_mask]
    )
    X_val, y_val, info_val = ready_rows(
        X_train_all.loc[val_mask], y_train_all.loc[val_mask], info_train_all.loc[val_mask]
    )
    X_train, y_train, info_train = ready_rows(X_train_all, y_train_all, info_train_all)
    X_test, y_test, info_test = ready_rows(X_test_raw, y_test_raw, info_test_raw)

    # Validasi Linear Regression.
    lr_val = make_pipeline(LinearRegression())
    lr_val.fit(X_fit, y_fit)
    lr_val_pred = predict_nonnegative(lr_val, X_val)
    lr_val_score = median_item_relative_mae(y_val, lr_val_pred, info_val)

    # Tuning Decision Tree hanya pada train/validation, tidak menyentuh test.
    tree_candidates = []
    for max_depth in [2, 3, 4, 5, 6, 8, None]:
        for min_samples_leaf in [1, 2, 5, 10, 20]:
            for min_samples_split in [2, 5, 10]:
                model = make_pipeline(
                    DecisionTreeRegressor(
                        random_state=42,
                        max_depth=max_depth,
                        min_samples_leaf=min_samples_leaf,
                        min_samples_split=min_samples_split,
                    )
                )
                model.fit(X_fit, y_fit)
                pred = predict_nonnegative(model, X_val)
                score = median_item_relative_mae(y_val, pred, info_val)
                tree_candidates.append(
                    {
                        "max_depth": max_depth,
                        "min_samples_leaf": min_samples_leaf,
                        "min_samples_split": min_samples_split,
                        "median_item_relative_mae": score,
                    }
                )

    tuning = pd.DataFrame(tree_candidates).sort_values(
        ["median_item_relative_mae", "max_depth", "min_samples_leaf", "min_samples_split"],
        na_position="last",
    ).reset_index(drop=True)
    best = tuning.iloc[0].to_dict()
    best_depth = None if pd.isna(best["max_depth"]) else int(best["max_depth"])
    best_leaf = int(best["min_samples_leaf"])
    best_split = int(best["min_samples_split"])

    # Refit final models pada seluruh train (setelah membuang riwayat lag yang belum cukup).
    final_models = {
        "Linear Regression": make_pipeline(LinearRegression()),
        "Decision Tree Regressor": make_pipeline(
            DecisionTreeRegressor(
                random_state=42,
                max_depth=best_depth,
                min_samples_leaf=best_leaf,
                min_samples_split=best_split,
            )
        ),
    }

    test_results = []
    predictions = pd.DataFrame(
        {
            "id_bahan": info_test["id_bahan"].to_numpy(),
            "minggu": info_test["minggu"].to_numpy(),
            "satuan_baku": info_test["satuan_baku"].to_numpy(),
            "target_aktual": np.asarray(y_test, dtype=float),
        }
    )

    for name, model in final_models.items():
        model.fit(X_train, y_train)
        pred = predict_nonnegative(model, X_test)
        metric = metrics_by_unit(y_test, pred, info_test)
        metric.insert(0, "model", name)
        test_results.append(metric)
        predictions[f"prediksi_{'lr' if name.startswith('Linear') else 'dt'}"] = pred

    metrics = pd.concat(test_results, ignore_index=True)
    baseline = pd.read_csv(BASELINE_PATH)
    baseline = baseline.rename(columns={"baseline": "model"})

    # Tabel gabungan agar dapat dibandingkan per satuan; baseline tetap angka resmi paket.
    comparison_rows = []
    for _, r in baseline.iterrows():
        comparison_rows.append(
            {
                "model": "Baseline: " + r["model"],
                "satuan_baku": r["satuan_baku"],
                "n": int(r["n_baris_test"]),
                "MAE": float(r["MAE"]),
                "RMSE": float(r["RMSE"]),
                "rata2_target": float(r["rata2_target"]),
            }
        )
    for _, r in metrics.iterrows():
        comparison_rows.append(r.to_dict())
    comparison = pd.DataFrame(comparison_rows)

    validation_summary = pd.DataFrame(
        [
            {
                "model": "Linear Regression",
                "median_MAE_relatif_per_bahan": lr_val_score,
                "validation_minggu_awal": str(val_start.date()),
                "validation_minggu_akhir": str(pd.Timestamp(val_weeks[-1]).date()),
                "n_validation": int(len(y_val)),
            },
            {
                "model": "Decision Tree Regressor (best)",
                "median_MAE_relatif_per_bahan": float(best["median_item_relative_mae"]),
                "validation_minggu_awal": str(val_start.date()),
                "validation_minggu_akhir": str(pd.Timestamp(val_weeks[-1]).date()),
                "n_validation": int(len(y_val)),
            },
        ]
    )

    # Include best tree parameters as a small JSON companion file.
    config = {
        "data_label": "SIMULASI/DEMO - bukan data operasional Sultaf",
        "sklearn_version": sklearn.__version__,
        "validation": {
            "method": "8 minggu terakhir dari train, chronological holdout",
            "week_start": str(val_start.date()),
            "week_end": str(pd.Timestamp(val_weeks[-1]).date()),
            "n_validation_after_history_filter": int(len(y_val)),
        },
        "training": {
            "n_train_rows_original": int(len(y_train_all)),
            "n_train_rows_used": int(len(y_train)),
            "n_test_rows_original": int(len(y_test_raw)),
            "n_test_rows_used": int(len(y_test)),
            "dropped_train_rows_due_to_missing_history": int(len(y_train_all) - len(y_train)),
            "dropped_test_rows_due_to_missing_history": int(len(y_test_raw) - len(y_test)),
            "missing_price_policy": "median imputation fitted on train only, with missingness indicator",
            "missing_lag_policy": "drop rows where lag_1, lag_2, or rata2_4_minggu_sebelumnya is missing",
            "categorical_encoding": "OneHotEncoder(handle_unknown='ignore'), fitted on train only",
            "postprocessing": "negative predictions clipped to zero",
        },
        "decision_tree_best_params": {
            "max_depth": best_depth,
            "min_samples_leaf": best_leaf,
            "min_samples_split": best_split,
            "random_state": 42,
        },
        "selection_metric": "median MAE relatif per bahan = median across items of item MAE / item mean target on validation",
        "test_policy": "test split used only once for final evaluation after model selection",
    }

    tuning.to_csv(OUTPUT_DIR / "tuning_decision_tree.csv", index=False)
    validation_summary.to_csv(OUTPUT_DIR / "hasil_validasi.csv", index=False)
    metrics.to_csv(OUTPUT_DIR / "metrik_model_test.csv", index=False)
    comparison.to_csv(OUTPUT_DIR / "perbandingan_baseline_dan_model.csv", index=False)
    predictions.to_csv(OUTPUT_DIR / "prediksi_test.csv", index=False)
    (OUTPUT_DIR / "konfigurasi_eksperimen.json").write_text(
        json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print("=== DATA & SPLIT ===")
    print(f"Train original: {len(y_train_all)} | train used: {len(y_train)}")
    print(f"Validation: {len(y_val)} rows | {val_start.date()} s.d. {pd.Timestamp(val_weeks[-1]).date()}")
    print(f"Test original: {len(y_test_raw)} | test used: {len(y_test)}")
    print("\n=== VALIDATION (tuning only) ===")
    print(validation_summary.to_string(index=False))
    print("\n=== BEST DECISION TREE ===")
    print({"max_depth": best_depth, "min_samples_leaf": best_leaf, "min_samples_split": best_split})
    print("\n=== FINAL TEST METRICS ===")
    print(metrics.round(3).to_string(index=False))
    print("\n=== COMPARISON WITH BASELINES ===")
    print(comparison.round(3).to_string(index=False))
    print(f"\nFiles saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    warnings.filterwarnings("ignore", category=FutureWarning)
    main()
