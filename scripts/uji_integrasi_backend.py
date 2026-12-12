"""Uji penerimaan integrasi backend (live): ambil data lewat klien, hitung dengan adapter, bandingkan dengan SQL mandiri.

Syarat: backend lokal hidup dan berisi data uji (scripts/seed_api_uji.py), env SULTAF_API_URL/SULTAF_API_KEY terisi.
Opsional rekonsiliasi SQL: SULTAF_UJI_SQL_CMD = perintah yang mencetak "jumlah_item|item_berharga|total_rupiah" (satu baris).
Keluaran: JSON ringkas ke stdout; kode keluar 0 bila semua pemeriksaan lulus. Tidak menulis ke backend.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds import api_adapter as A  # noqa: E402
from sultaf_ds import api_client as C  # noqa: E402


def main() -> int:
    k = C.konfigurasi_dari_env()
    if k is None:
        print("SULTAF_API_URL belum diatur", file=sys.stderr)
        return 2
    data = C.ambil_semua(k)
    katalog = pd.read_csv(ROOT / "data" / "processed" / "katalog_bahan.csv")
    peta = A.peta_bahan(data["barang"], katalog)
    beli, tolak = A.pembelian_dari_barang_masuk(data["barang_masuk"], peta, k.label)
    r = A.ringkasan_pembelian(beli)
    periksa = {
        "total_biaya_backend_sama_dengan_hitung_ulang": abs(
            sum(m.get("total_biaya") or 0 for m in data["barang_masuk"]) - (r["total_pengeluaran_tercatat_idr"] or 0)) < 0.5,
        "tidak_ada_item_hilang": len(beli) + len(tolak) == sum(len(m["items"]) for m in data["barang_masuk"]),
        "harga_nol_bukan_rp0": bool(beli[beli["harga_api"].isna()]["total_biaya_idr"].isna().all()),
        "semua_baris_berlabel": bool((beli["label_data"] == k.label).all()),
    }
    sql = os.environ.get("SULTAF_UJI_SQL_CMD")
    sql_hasil = None
    if sql:
        j, h, t = subprocess.run(sql, shell=True, capture_output=True, text=True, check=True).stdout.strip().split("|")
        sql_hasil = {"jumlah_item": int(j), "item_berharga": int(h), "total_rupiah": float(t)}
        periksa["cocok_dengan_sql_mandiri"] = (sql_hasil["jumlah_item"] == r["item_terbeli"]
                                               and sql_hasil["item_berharga"] == r["item_terbeli_dengan_harga"]
                                               and abs(sql_hasil["total_rupiah"] - r["total_pengeluaran_tercatat_idr"]) < 0.5)
    print(json.dumps({"sumber": data["sumber"], "diambil_pada": data["diambil_pada"], "ringkasan_ds": r,
                      "sql_mandiri": sql_hasil, "baris_ditolak": len(tolak), "pemeriksaan": periksa}, indent=2, ensure_ascii=False))
    return 0 if all(periksa.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
