"""Contoh keluaran untuk F27: estimasi kuantitas permintaan mingguan per bahan (BELUM tampil di web).

    .venv/Scripts/python scripts/buat_estimasi_mingguan.py

Metode: rata-rata 4 minggu lengkap terakhir (prediktor default; bukan model terlatih). Data SIMULASI.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "outputs" / "fr09" / "fr09_kuantitas_mingguan.csv"
OUT = ROOT / "outputs" / "integration"
METODE = "rata_rata_4_minggu"


def hitung() -> pd.DataFrame:
    d = pd.read_csv(DATA, parse_dates=["minggu"])
    d = d[d["minggu_lengkap"].astype(bool)]
    terakhir = d["minggu"].max()
    target = terakhir + pd.Timedelta(weeks=1)
    jendela = d[d["minggu"] > terakhir - pd.Timedelta(weeks=4)]
    g = jendela.groupby(["id_bahan", "satuan_baku"])["target_kuantitas_diminta"].agg(["mean", "size"]).reset_index()
    g = g[g["size"] == 4]  # tanpa 4 minggu penuh tidak diestimasi, bukan diisi 0
    nama = pd.read_csv(ROOT / "data" / "processed" / "katalog_bahan.csv")[["id_bahan", "nama_bahan"]]
    out = g.merge(nama, on="id_bahan")
    return pd.DataFrame({
        "id_bahan": out["id_bahan"], "nama_bahan": out["nama_bahan"], "minggu_target": target.date().isoformat(),
        "estimasi_kuantitas": out["mean"].round(1), "satuan": out["satuan_baku"], "metode": METODE,
        "riwayat_dari": (terakhir - pd.Timedelta(weeks=3)).date().isoformat(),
        "riwayat_sampai_minggu": terakhir.date().isoformat(), "is_simulasi": True,
    }).sort_values("id_bahan").reset_index(drop=True)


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
        "data": t.to_dict(orient="records"),
    }
    (OUT / "estimasi_permintaan_mingguan.json").write_text(
        json.dumps(amplop, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(len(t), "bahan, minggu target", t["minggu_target"].iloc[0])
    print(t.head(4).to_string(index=False))


if __name__ == "__main__":
    main()
