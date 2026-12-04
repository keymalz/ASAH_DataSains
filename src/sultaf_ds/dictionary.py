"""Kamus data. Arti kolom ditulis manual; tipe, contoh, dan % kosong diambil dari data aktual."""

from __future__ import annotations

import pandas as pd

S_MENTAH = "dataset_sintetis_sultaf_jogja_MENTAH.xlsx"
S_ENRICH = "config/enrichment_*.csv (dari v1, atribut tidak ada di file mentah)"
S_PIPE = "dihitung pipeline"
S_SIM = "simulate.py (SIMULASI, seed 20261204)"

# kolom: (arti, satuan, aturan_kosong, kunci, sumber)
SPEC: dict[str, dict[str, tuple]] = {
    "katalog_bahan": {
        "_grain": "1 baris = 1 bahan baku (ID internal stabil)",
        "id_bahan": ("ID internal bahan, format Bnnn", "-", "tidak boleh kosong", "PK", f"{S_MENTAH} / Katalog Bahan"),
        "nama_bahan": ("Nama bahan baku yang ditampilkan", "-", "tidak boleh kosong", "", S_MENTAH),
        "alias_nama": ("Nama lain/sebutan pasar, dipisah '|', huruf kecil. Dipakai pencarian & Gen AI", "-", "boleh kosong", "", S_MENTAH),
        "spesifikasi": ("Spesifikasi yang harus dicek staf saat membeli", "-", "boleh kosong -> masuk review", "", S_MENTAH),
        "satuan_baku": ("Satuan baku untuk kuantitas & harga per satuan (g, ml, butir, lembar)", "-", "tidak boleh kosong", "", S_MENTAH),
        "dimensi_satuan": ("Jenis satuan: massa, volume, atau jumlah:<unit>. Konversi hanya sah dalam dimensi yang sama", "-", "tidak boleh kosong", "", S_PIPE),
        "kategori": ("Kelompok bahan (rempah, daging, sayur, ...)", "-", "kosong bila tidak ada di enrichment", "", S_ENRICH),
        "sumber_data": ("Asal entri", "-", "tidak boleh kosong", "", S_MENTAH),
        "is_dummy": ("True = data sintetis/demo", "boolean", "tidak boleh kosong", "", S_MENTAH),
        "sumber_baris_excel": ("Nomor baris di sheet mentah (header = baris 1)", "-", "-", "", S_PIPE),
        "sumber_baris_excel_digabung": ("Semua baris mentah yang digabung karena duplikat", "-", "kosong bila tidak ada duplikat", "", S_PIPE),
    },
    "resep_standar": {
        "_grain": "1 baris = 1 menu",
        "recipe_id": ("ID resep, format Rnnn", "-", "tidak boleh kosong", "PK", S_MENTAH),
        "nama_menu": ("Nama menu", "-", "tidak boleh kosong", "", S_MENTAH),
        "porsi_dasar": ("Jumlah porsi yang menjadi dasar komposisi", "porsi", "kosong -> review", "", S_MENTAH),
        "satuan_porsi": ("Selalu 'porsi'", "-", "-", "", S_PIPE),
        "sumber_data": ("Asal entri", "-", "-", "", S_PIPE), "is_dummy": ("True = sintetis", "boolean", "-", "", S_PIPE),
        "sumber_baris_excel": ("Nomor baris mentah", "-", "-", "", S_PIPE),
        "sumber_baris_excel_digabung": ("Baris mentah yang digabung", "-", "-", "", S_PIPE),
    },
    "komposisi_resep": {
        "_grain": "1 baris = 1 bahan dalam 1 resep",
        "recipe_id": ("ID resep", "-", "tidak boleh kosong", "PK1, FK resep_standar", S_MENTAH),
        "id_bahan": ("ID bahan", "-", "tidak boleh kosong", "PK2, FK katalog_bahan", S_MENTAH),
        "jumlah_untuk_porsi_dasar": ("Kebutuhan bahan untuk porsi_dasar, SUDAH dalam satuan baku", "satuan_baku", "kosong bila konversi tidak sah -> review", "", S_PIPE),
        "satuan": ("Satuan baku bahan (dari katalog)", "-", "-", "", S_PIPE),
        "jumlah_sumber": ("Nilai jumlah asli di file mentah, mis. '0.5 kg'", "-", "-", "", S_MENTAH),
        "satuan_sumber": ("Nilai kolom satuan asli", "-", "kosong di sumber", "", S_MENTAH),
        "flag_cleaning": ("Kode keputusan cleaning (satuan_di_jumlah_beda_kolom, satuan_kosong_diisi_satuan_baku, konversi_tidak_sah)", "-", "kosong = tidak ada isu", "", S_PIPE),
        "is_dummy": ("True = sintetis", "boolean", "-", "", S_PIPE),
        "sumber_baris_excel": ("Nomor baris mentah", "-", "-", "", S_PIPE),
        "sumber_baris_excel_digabung": ("Baris mentah yang digabung", "-", "-", "", S_PIPE),
    },
    "toko": {
        "_grain": "1 baris = 1 toko/pasar (direktori supplier)",
        "id_toko": ("ID internal toko, format Tnn", "-", "tidak boleh kosong", "PK", S_MENTAH),
        "nama_toko": ("Nama toko (varian penulisan disatukan)", "-", "tidak boleh kosong", "", S_MENTAH),
        "tipe_toko": ("pasar_tradisional, pasar_induk, swalayan, grosir, toko_timur_tengah", "-", "-", "", S_ENRICH),
        "alamat": ("Alamat dari sumber publik; belum dicek di lapangan", "-", "-", "", S_ENRICH),
        "kecamatan": ("Kecamatan", "-", "-", "", S_ENRICH), "kab_kota": ("Kabupaten/kota", "-", "-", "", S_ENRICH),
        "link_maps": ("Link pencarian Google Maps (bukan koordinat)", "URL", "-", "", S_MENTAH),
        "sumber_alamat": ("URL sumber publik alamat", "URL", "-", "", S_ENRICH),
        "is_dummy_harga_stok": ("True = harga & stok toko ini sintetis", "boolean", "-", "", S_PIPE),
        "label_data": ("Label tampilan wajib: data demo", "-", "-", "", S_PIPE),
        "n_baris_penawaran_mentah": ("Jumlah baris penawaran mentah toko ini", "baris", "-", "", S_PIPE),
    },
    "riwayat_penawaran": {
        "_grain": "1 baris = penawaran 1 toko untuk 1 bahan pada 1 tanggal (mingguan, Senin). Riwayat TIDAK dihapus",
        "id_toko": ("ID toko", "-", "tidak boleh kosong", "PK1, FK toko", S_MENTAH),
        "nama_toko": ("Nama toko", "-", "-", "", S_PIPE),
        "id_bahan": ("ID bahan", "-", "tidak boleh kosong", "PK2, FK katalog_bahan", S_MENTAH),
        "nama_bahan": ("Nama bahan", "-", "-", "", S_PIPE),
        "tanggal_harga": ("Tanggal penawaran (format sumber campuran, diasumsikan hari-bulan-tahun)", "tanggal", "kosong -> baris dikeluarkan", "PK3", S_MENTAH),
        "ketersediaan": ("tersedia / terbatas / habis", "-", "kosong = tidak diketahui", "", S_MENTAH),
        "harga_per_satuan": ("Harga PENAWARAN per satuan_harga (bukan pengeluaran)", "Rp per satuan_harga", "kosong/0/'-' = tidak diketahui (tidak diisi 0)", "", S_MENTAH),
        "satuan_harga": ("Satuan harga penawaran (kg, 100g, ons, l, pak, ...)", "-", "-", "", S_MENTAH),
        "faktor_ke_satuan_baku": ("1 satuan_harga = faktor x satuan_baku", "-", "kosong bila konversi tidak sah", "", S_PIPE),
        "satuan_baku": ("Satuan baku bahan", "-", "-", "", S_PIPE),
        "harga_per_satuan_baku": ("harga_per_satuan / faktor_ke_satuan_baku", "Rp per satuan_baku", "kosong bila harga atau konversi tidak ada", "", S_PIPE),
        "flag_outlier_harga": ("True bila rasio ke median lokal >2,0 atau <0,4", "boolean", "-", "", S_PIPE),
        "rasio_ke_median_lokal": ("Harga dibagi median deret toko-bahan ±3 minggu", "rasio", "kosong bila tidak bisa dihitung", "", S_PIPE),
        "harga_sumber": ("Teks harga asli", "-", "-", "", S_MENTAH),
        "tanggal_sumber": ("Teks/serial tanggal asli", "-", "-", "", S_MENTAH),
        "aturan_tanggal": ("Aturan parsing tanggal yang dipakai", "-", "-", "", S_PIPE),
        "sumber_data": ("Asal entri", "-", "-", "", S_PIPE), "is_dummy": ("True = sintetis", "boolean", "-", "", S_PIPE),
        "sumber_baris_excel": ("Nomor baris mentah", "-", "-", "", S_PIPE),
        "sumber_baris_excel_digabung": ("Baris mentah yang digabung karena duplikat identik", "-", "-", "", S_PIPE),
    },
    "intent_berlabel": {
        "_grain": "1 baris = 1 kalimat berlabel (untuk Gen AI, BUKAN data transaksi)",
        "text": ("Kalimat koki/staf", "-", "tidak boleh kosong", "PK", S_MENTAH),
        "label": ("Salah satu dari 7 intent (snake_case)", "-", "tidak boleh kosong", "", S_MENTAH),
        "source": ("Asal kalimat (template_v1)", "-", "-", "", S_MENTAH),
        "is_synthetic": ("True = kalimat sintetis", "boolean", "kosong -> True", "", S_MENTAH),
        "sumber_baris_excel": ("Nomor baris mentah", "-", "-", "", S_PIPE),
        "sumber_baris_excel_digabung": ("Baris mentah yang digabung", "-", "-", "", S_PIPE),
    },
    "histori_belanja_simulasi": {
        "_grain": "1 baris = 1 item permintaan belanja (satu toko per item). SELURUHNYA SIMULASI",
        "request_id": ("ID permintaan koki", "-", "tidak boleh kosong", "FK", S_SIM),
        "request_item_id": ("ID item permintaan", "-", "tidak boleh kosong", "PK", S_SIM),
        "id_bahan": ("ID bahan", "-", "-", "FK katalog_bahan", S_SIM), "nama_bahan": ("Nama bahan", "-", "-", "", S_SIM),
        "kategori": ("Kategori bahan", "-", "-", "", S_SIM),
        "waktu_permintaan": ("Waktu koki mengajukan", "datetime WIB", "-", "", S_SIM),
        "kuantitas_diminta": ("Kuantitas yang diminta", "satuan_baku", "-", "", S_SIM),
        "satuan_baku": ("Satuan kuantitas & harga", "-", "-", "", S_SIM),
        "urgensi": ("normal / urgent", "-", "-", "", S_SIM),
        "kuantitas_dibeli": ("Kuantitas terbeli dalam skenario; 0 = gagal (diketahui), kosong = PENDING", "satuan_baku", "kosong = belum dibelanjakan", "", S_SIM),
        "harga_aktual_per_satuan": ("Harga realisasi DALAM SKENARIO per satuan baku", "Rp per satuan_baku", "kosong = tidak diketahui (lihat catatan_harga)", "", S_SIM),
        "total_biaya_aktual": ("kuantitas_dibeli x harga_aktual_per_satuan", "Rp", "kosong bila harga tidak diketahui", "", S_SIM),
        "harga_penawaran_acuan_per_satuan": ("Harga penawaran toko minggu itu (pembanding, BUKAN pengeluaran)", "Rp per satuan_baku", "-", "", S_SIM),
        "id_toko_aktual": ("Toko tempat membeli", "-", "kosong bila gagal/pending", "FK toko", S_SIM),
        "id_toko_dicoba": ("Toko yang didatangi (termasuk saat gagal)", "-", "-", "FK toko", S_SIM),
        "status": ("TERBELI_PENUH / TERBELI_SEBAGIAN / GAGAL / PENDING", "-", "tidak boleh kosong", "", S_SIM),
        "alasan_ketidakpenuhan": ("stok_toko_terbatas, stok_habis_di_toko, tidak_ada_toko_tersedia, spesifikasi_tidak_sesuai", "-", "kosong bila penuh/pending", "", S_SIM),
        "catatan_harga": ("tercatat / harga_belum_dicatat / konversi_satuan_tidak_sah / harga_penawaran_kosong", "-", "kosong bila tidak terbeli", "", S_SIM),
        "waktu_pembelian": ("Waktu pembelian dalam skenario", "datetime WIB", "kosong bila gagal/pending", "", S_SIM),
        "minggu_penawaran_acuan": ("Minggu penawaran yang dipakai skenario", "tanggal", "-", "", S_SIM),
        "sumber_data": ("Label sumber simulasi", "-", "-", "", S_SIM), "is_simulasi": ("Selalu True", "boolean", "-", "", S_SIM),
    },
}


def build(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for table, spec in SPEC.items():
        df = tables.get(table)
        for col, meta in spec.items():
            if col == "_grain":
                continue
            arti, satuan, kosong, kunci, sumber = meta
            if df is not None and col in df.columns:
                s = df[col]
                tipe = _type(s)
                non_null = s.dropna()
                contoh = str(non_null.iloc[0]) if len(non_null) else ""
                pct_kosong = round(100 * s.isna().mean(), 1)
            else:
                tipe, contoh, pct_kosong = "-", "", None
            rows.append(dict(tabel=table, grain=spec["_grain"], kolom=col, arti=arti, tipe=tipe, satuan=satuan,
                             contoh=contoh[:60], pct_kosong=pct_kosong, aturan_kosong=kosong, kunci=kunci, sumber=sumber))
        if df is not None:
            undocumented = [c for c in df.columns if c not in spec]
            if undocumented:
                raise ValueError(f"Kolom {table} belum ada di kamus data: {undocumented}")
    return pd.DataFrame(rows)


def _type(s: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(s) or (s.dtype == object and len(s.dropna()) and s.dropna().map(lambda v: isinstance(v, bool)).all()):
        return "boolean"
    if pd.api.types.is_integer_dtype(s):
        return "integer"
    if pd.api.types.is_float_dtype(s):
        return "decimal"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "datetime"
    return "teks"
