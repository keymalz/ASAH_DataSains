"""Contoh keluaran untuk F27: estimasi kuantitas permintaan mingguan per bahan (BELUM tampil di web).

    .venv/Scripts/python scripts/buat_estimasi_mingguan.py

Metode: rata-rata 4 minggu lengkap terakhir (prediktor default; bukan model terlatih). Data SIMULASI.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds import forecasting as F  # noqa: E402
DATA = ROOT / "outputs" / "fr09" / "fr09_kuantitas_mingguan.csv"
OUT = ROOT / "outputs" / "integration"
METODE_PRODUKSI = "rata2_4_minggu"


def hitung() -> pd.DataFrame:
    katalog = pd.read_csv(ROOT / "data" / "processed" / "katalog_bahan.csv")
    return F.prediksi_mingguan(DATA, katalog, METODE_PRODUKSI)


def main() -> None:
    t = hitung()
    t.assign(label_data="DATA SIMULASI - bukan data Sultaf").to_csv(
        OUT / "estimasi_permintaan_mingguan.csv", index=False, lineterminator="\n")
    amplop = {
        "nama_output": "estimasi_kuantitas_permintaan_mingguan",
        "status": "PROPOSED",
        "jenis_data": "SIMULASI",
        "is_simulasi": True,
        "label_data": "DATA SIMULASI - estimasi permintaan, bukan stok habis dan bukan data Sultaf",
        "sumber_data": "outputs/fr09/fr09_kuantitas_mingguan.csv",
        "metode": "rata-rata 4 minggu lengkap terakhir (bukan model terlatih)",
        "data": t.astype(object).where(t.notna(), None).to_dict(orient="records"),
    }
    (OUT / "estimasi_permintaan_mingguan.json").write_text(
        json.dumps(amplop, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(t["status"].value_counts().to_dict(), "minggu target", t["minggu_target"].iloc[0])
    print(t.head(4).to_string(index=False))


if __name__ == "__main__":
    main()
