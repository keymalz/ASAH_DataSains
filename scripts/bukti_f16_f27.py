"""Telusur LOKAL untuk F16 dan F27. Bukan bukti integrasi: tidak ada backend atau web yang disentuh.

    .venv/Scripts/python scripts/bukti_f16_f27.py

F16: satu item fixture dari CSV sampai angka KPI (fungsi yang sama dengan dashboard), pada ledger sementara.
F27: satu nilai di JSON estimasi dicocokkan dengan rata-rata 4 minggu dari data sumbernya.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds import dashboard_data as D  # noqa: E402
from sultaf_ds import item_import as I  # noqa: E402

E2E = ROOT / "contracts" / "contoh" / "skenario_e2e"
OUT = ROOT / "reports" / "bukti_f16_f27.json"
ITEM = "REQ-E2E-002-01"
BAHAN = "B001"


def telusur_f16() -> list[dict]:
    ref = D.muat_referensi(ROOT)
    awal = (E2E / "01_batch_awal.csv").read_bytes()
    update = (E2E / "02_batch_update.csv").read_bytes()
    # koreksi harga item yang sama (55 -> 60): biaya harus diganti, bukan ditambahkan
    koreksi = update.replace(b",55,110000,", b",60,120000,")
    if koreksi == update:
        raise RuntimeError("fixture 02 berubah; baris koreksi tidak bisa dibuat")
    langkah = []
    with tempfile.TemporaryDirectory() as tmp:
        ledger = Path(tmp) / "ledger.csv"
        for nama, isi, file in [("batch awal", awal, "01.csv"), ("item dibeli", update, "02.csv"),
                                ("unggah ulang file yang sama", update, "02.csv"),
                                ("koreksi harga item yang sama", koreksi, "02_koreksi.csv")]:
            h = I.impor(isi, file, ledger, ref["katalog"], ref["toko"], "fixture e2e (UJI)", True)
            aktif = D.siapkan(I.item_aktif(ledger, ref["katalog"]))
            item = aktif[aktif["request_item_id"] == ITEM]
            semua = pd.read_csv(ledger, dtype=str)
            biaya = item["total_biaya_aktual"].iloc[0]
            langkah.append({
                "langkah": nama, "status_impor": h["status"], "request_item_id": ITEM,
                "status_item": item["status"].iloc[0], "biaya_item_idr": None if pd.isna(biaya) else float(biaya),
                "kpi_pengeluaran_idr": float(D.hitung(aktif)["ringkasan"]["total_pengeluaran_tercatat_idr"]),
                "versi_aktif_item": len(item), "versi_tersimpan_item": int((semua["request_item_id"] == ITEM).sum()),
            })
    return langkah


def telusur_f27() -> dict:
    j = json.loads((ROOT / "outputs" / "integration" / "estimasi_permintaan_mingguan.json").read_text("utf-8"))
    baris = next(b for b in j["data"] if b["id_bahan"] == BAHAN)
    d = pd.read_csv(ROOT / j["sumber_data"], parse_dates=["minggu"])
    d = d[(d["id_bahan"] == BAHAN) & d["minggu_lengkap"].astype(bool)].sort_values("minggu").tail(4)
    rata = float(d["target_kuantitas_diminta"].mean())
    return {
        "id_bahan": BAHAN, "nama_bahan": baris["nama_bahan"], "minggu_target": baris["minggu_target"],
        "satuan": baris["satuan"], "metode": baris["metode"], "label": j["label_data"],
        "nilai_sumber_per_minggu": {m.date().isoformat(): float(v)
                                    for m, v in zip(d["minggu"], d["target_kuantitas_diminta"])},
        "rata_rata_dihitung_ulang": rata, "nilai_di_json": baris["estimasi_kuantitas"],
        "cocok": abs(rata - baris["estimasi_kuantitas"]) <= 0.05,
    }


def main() -> int:
    hasil = {"catatan": "Data UJI/SIMULASI. Lokal saja: belum ada backend, database, atau web yang terhubung.",
             "f16_telusur_item": telusur_f16(), "f27_telusur_estimasi": telusur_f27()}
    OUT.write_text(json.dumps(hasil, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(pd.DataFrame(hasil["f16_telusur_item"]).drop(columns="request_item_id").to_string(index=False))
    print(json.dumps(hasil["f27_telusur_estimasi"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
