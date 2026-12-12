"""Evaluasi forecasting permintaan mingguan (FR-09, FR-19) -> reports/forecast/.

    .venv/Scripts/python scripts/evaluasi_forecast.py

Semua logika ada di ``sultaf_ds.forecasting``; berkas ini hanya menjalankan dan menulis hasil.
Data SIMULASI: hasilnya mengukur kemampuan meniru simulator, bukan akurasi di dapur Sultaf.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import sklearn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds import forecasting as F  # noqa: E402

DATA = ROOT / "outputs" / "fr09" / "fr09_kuantitas_mingguan.csv"
OUT = ROOT / "reports" / "forecast"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    h = F.evaluasi(DATA)
    nama = h["validasi_bergulir"]["prediktor"].map(F.NAMA_PREDIKTOR)
    h["validasi_bergulir"].assign(nama_prediktor=nama, label_data=F.LABEL).to_csv(
        OUT / "validasi_bergulir.csv", index=False, lineterminator="\n")
    h["metrik_test"].assign(nama_prediktor=h["metrik_test"]["prediktor"].map(F.NAMA_PREDIKTOR),
                            label_data=F.LABEL).round(4).to_csv(OUT / "metrik_test.csv", index=False,
                                                                lineterminator="\n")
    h["tuning_dt"].to_csv(OUT / "tuning_decision_tree.csv", index=False, lineterminator="\n")
    pilihan = {
        "label_data": F.LABEL,
        "target": "kuantitas permintaan belanja per minggu per bahan (satuan baku), bukan stok atau pemakaian",
        "aturan_pemilihan": "rata-rata median MAE relatif per bahan pada 3 jendela validasi bergulir (8 minggu) "
                            "DI DALAM train; test tidak dipakai untuk memilih",
        "jendela_validasi": h["jendela"],
        "rata_validasi": {k: round(float(v), 6) for k, v in h["rata_validasi"].items()},
        "metode_terpilih_validasi": h["metode_terpilih"],
        "metode_produksi": F.metode_produksi(h),
        "model_ml_terpasang": False,
        "catatan": "Metode terpilih adalah baseline statistik; tidak ada model ML yang dipasang di aplikasi.",
        "hiperparameter_decision_tree": h["params_dt"],
        "n_train_dipakai": h["n_train"], "n_test_dipakai": h["n_test"],
        "scikit_learn": sklearn.__version__,
    }
    (OUT / "pemilihan_metode.json").write_text(json.dumps(pilihan, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8")
    print(h["rata_validasi"].round(4).to_string())
    print("terpilih:", h["metode_terpilih"])


if __name__ == "__main__":
    main()
