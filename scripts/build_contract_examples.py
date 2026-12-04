"""Buat contoh JSON kontrak (contracts/contoh/) dari output pipeline terakhir.

Jalankan setelah ``python run_pipeline.py``. Contoh diambil dari output nyata lalu
dipotong supaya pendek; semua berlabel SIMULASI/SINTETIS. Satu contoh arah
app -> DS (``input_item_belanja.json``) dibuat dari histori simulasi karena
aplikasi belum menyimpan data ini.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/integration"
DST = ROOT / "contracts/contoh"


def load(name: str) -> dict:
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def save(name: str, obj: dict) -> None:
    DST.mkdir(parents=True, exist_ok=True)
    (DST / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("tulis", DST / name)


def main() -> None:
    # 1. DS -> app: ringkasan pengeluaran (2 kategori saja)
    d = load("ringkasan_pengeluaran.json")
    d["data"] = {"ringkasan": d["data"]["ringkasan"], "per_kategori": d["data"]["per_kategori"][:2],
                 "per_toko": d["data"].get("per_toko", [])[:1]}
    save("output_ringkasan_pengeluaran.json", d)

    # 2. DS -> app: penawaran terkini, satu contoh untuk tiap status_harga
    d = load("penawaran_terkini.json")
    seen, keep = set(), []
    for row in d["data"]:
        if row["status_harga"] not in seen:
            seen.add(row["status_harga"])
            keep.append(row)
    d["data"] = keep
    save("output_penawaran_terkini.json", d)

    # 3. DS -> app: item belum terpenuhi (satu PENDING, satu SEBAGIAN, satu GAGAL)
    d = load("item_belum_terpenuhi.json")
    items = d["data"]["item_14_hari_terakhir"]
    pick = []
    for st in ["PENDING", "TERBELI_SEBAGIAN", "GAGAL"]:
        pick += [x for x in items if x["status"] == st][:1]
    d["data"] = {"item_14_hari_terakhir": pick}
    save("output_item_belum_terpenuhi.json", d)

    # 4. app -> DS: bentuk item belanja yang diusulkan (diisi dari simulasi sebagai contoh)
    h = pd.read_csv(ROOT / "data/simulation/histori_belanja_simulasi.csv")
    rows = []
    for st, note in [("TERBELI_PENUH", "tercatat"), ("TERBELI_PENUH", "harga_belum_dicatat"), ("TERBELI_SEBAGIAN", None),
                     ("GAGAL", None), ("PENDING", None)]:
        q = h[h["status"] == st]
        if note:
            q = q[q["catatan_harga"] == note]
        r = q.iloc[0]
        num = lambda v: None if pd.isna(v) else float(v)  # noqa: E731
        txt = lambda v: None if pd.isna(v) else str(v)  # noqa: E731
        rows.append({
            "request_id": r.request_id, "request_item_id": r.request_item_id,
            "kode_bahan": r.id_bahan, "id_bahan_app": None,
            "waktu_permintaan": pd.Timestamp(r.waktu_permintaan).strftime("%Y-%m-%dT%H:%M:%S+07:00"),
            "urgensi": r.urgensi, "kuantitas_diminta": float(r.kuantitas_diminta), "satuan": r.satuan_baku,
            "status_item": r.status, "kuantitas_dibeli": num(r.kuantitas_dibeli),
            "alasan_tidak_penuh": txt(r.alasan_ketidakpenuhan),
            "harga_beli_aktual_per_satuan": num(r.harga_aktual_per_satuan),
            "total_biaya_aktual": num(r.total_biaya_aktual),
            "kode_toko_aktual": txt(r.id_toko_aktual),
            "waktu_pembelian": None if pd.isna(r.waktu_pembelian)
            else pd.Timestamp(r.waktu_pembelian).strftime("%Y-%m-%dT%H:%M:%S+07:00"),
            "terakhir_diubah": "2026-12-04T09:00:00+07:00",
        })
    save("input_item_belanja.json", {
        "kontrak": {"nama": "sultaf-analitik-ds", "versi": "0.2.0", "status": "PROPOSED",
                    "dokumen": "data_science/contracts/KONTRAK_DATA_ANALITIK.md"},
        "nama_output": "item_belanja", "arah": "aplikasi -> DS",
        "jenis_data": "SIMULASI", "is_simulasi": True,
        "label_data": "CONTOH BENTUK DATA - nilai dari histori simulasi, bukan transaksi Sultaf",
        "periode": {"mulai": "2025-12-01", "selesai": "2025-12-31", "zona_waktu": "Asia/Jakarta (WIB)",
                    "basis": "waktu_permintaan"},
        "terakhir_diperbarui": "2026-12-04T09:00:00+07:00",
        "sumber_data": ["aplikasi Sultaf (usulan); contoh ini dari data/simulation/histori_belanja_simulasi.csv"],
        "aturan_null": "null = belum tercatat / tidak berlaku, BUKAN 0.",
        "data": rows,
    })


if __name__ == "__main__":
    main()
