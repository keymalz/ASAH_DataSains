"""Isi backend LOKAL dengan data uji lewat operasi API biasa (toko, barang, pesanan, barang masuk).

Hanya untuk lingkungan uji: menolak host selain localhost/127.0.0.1. Kredensial manajemen uji dari environment
(SULTAF_SEED_USER, SULTAF_SEED_PASSWORD); tidak dicetak. Tanggal tetap supaya hasilnya bisa dihitung tangan.
Data di sini FIKTIF (nama bahan mengikuti katalog DS agar pemetaan teruji) dan bukan transaksi Sultaf.
"""

import json
import os
import sys
import urllib.request
from urllib.parse import urlparse

BASE = os.environ.get("SULTAF_API_URL", "http://localhost:3110").rstrip("/")


def panggil(metode: str, jalur: str, badan=None, token: str | None = None):
    req = urllib.request.Request(BASE + jalur, method=metode,
                                 data=json.dumps(badan).encode() if badan is not None else None,
                                 headers={"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)


def main() -> int:
    if urlparse(BASE).hostname not in ("localhost", "127.0.0.1"):
        print("Ditolak: skrip seed hanya boleh menyasar backend lokal.")
        return 2
    token = panggil("POST", "/api/auth/login", {"username": os.environ["SULTAF_SEED_USER"],
                                                "password": os.environ["SULTAF_SEED_PASSWORD"]})["token"]
    if panggil("GET", "/api/barang", token=token):
        print("Backend sudah berisi barang; seed dibatalkan agar tidak menggandakan data.")
        return 1
    toko = {n: panggil("POST", "/api/toko", {"nama": n, "alamat": a}, token)["id"] for n, a in
            [("Pasar Giwangan (uji)", "Yogyakarta"), ("Toko Contoh Rempah (uji)", "Yogyakarta")]}
    t1, t2 = toko["Pasar Giwangan (uji)"], toko["Toko Contoh Rempah (uji)"]
    barang = {}
    for nama, jenis, satuan, ids in [("Beras basmati", "pokok", "kg", [t1]), ("Daging kambing", "daging", "kg", [t1]),
                                     ("Air mawar", "bumbu", "l", [t2]), ("Telur ayam", "pokok", "kg", [t1]),
                                     ("Roti pita", "roti", "pak", [t2]), ("Kapulaga hijau", "rempah", "kg", [t2]),
                                     ("Saffron", "rempah", "g", [t2])]:
        barang[nama] = panggil("POST", "/api/barang", {"nama": nama, "jenis": jenis, "stock": 0, "min_stok": 1,
                                                       "satuan": satuan, "toko_ids": ids}, token)["id"]
    pes = panggil("POST", "/api/pesanan", {"tanggal": "2026-12-01", "catatan": "Pesanan uji 1", "items": [
        {"id_barang": barang["Beras basmati"], "id_toko": t1, "jumlah": 5},
        {"id_barang": barang["Daging kambing"], "id_toko": t1, "jumlah": 3.2}]}, token)
    panggil("POST", "/api/pesanan", {"tanggal": "2026-12-03", "catatan": "Pesanan uji 2", "items": [
        {"id_barang": barang["Roti pita"], "id_toko": t2, "jumlah": 3}]}, token)

    def masuk(tanggal, toko_id, items, id_pesanan=None):
        badan = {"tanggal": tanggal, "id_toko": toko_id, "items": items}
        if id_pesanan:
            badan["id_pesanan"] = id_pesanan
        panggil("POST", "/api/barang-masuk", badan, token)

    masuk("2026-12-01", t1, [{"id_barang": barang["Beras basmati"], "jumlah": 5, "harga_dibayar": 53000},
                             {"id_barang": barang["Daging kambing"], "jumlah": 3.2}], pes["id"])
    masuk("2026-12-02", t2, [{"id_barang": barang["Air mawar"], "jumlah": 2, "harga_dibayar": 40000},
                             {"id_barang": barang["Roti pita"], "jumlah": 3, "harga_dibayar": 15000}])
    masuk("2026-12-02", t1, [{"id_barang": barang["Telur ayam"], "jumlah": 10, "harga_dibayar": 28000}])
    masuk("2026-12-03", t2, [{"id_barang": barang["Kapulaga hijau"], "jumlah": 0.5, "harga_dibayar": 250000},
                             {"id_barang": barang["Saffron"], "jumlah": 5, "harga_dibayar": 95000}])
    print(json.dumps({"toko": len(toko), "barang": len(barang), "pesanan": 2, "barang_masuk": 4}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
