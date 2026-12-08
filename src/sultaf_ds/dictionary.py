"""Kamus data. Arti kolom ditulis manual; tipe, contoh, dan % kosong diambil dari data aktual."""

from __future__ import annotations

import pandas as pd

S_MENTAH = "dataset_sintetis_sultaf_jogja_MENTAH.xlsx"
S_ENRICH = "config/enrichment_*.csv (dari v1, atribut tidak ada di file mentah)"
S_PIPE = "dihitung pipeline"
S_SIM = "simulate.py (SIMULASI, seed 20261204)"
S_CSV = "CSV item belanja yang diunggah"
S_IMPOR = "diisi item_import.py saat impor"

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
        "sumber_kategori": ("Asal nilai kategori (provenance enrichment)", "-", "kosong bila enrichment dimatikan", "", S_ENRICH),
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
        "sumber_faktor_konversi": ("satuan_standar (g/kg/ml/l) atau konversi_khusus_disetujui", "-", "kosong bila tidak ada faktor sah", "", S_PIPE),
        "satuan_baku": ("Satuan baku bahan", "-", "-", "", S_PIPE),
        "harga_per_satuan_baku": ("harga_per_satuan / faktor_ke_satuan_baku", "Rp per satuan_baku", "kosong bila harga atau konversi tidak ada", "", S_PIPE),
        "flag_outlier_harga": ("True bila rasio ke median lokal >2,0 atau <0,4", "boolean", "-", "", S_PIPE),
        "rasio_ke_median_lokal": ("Harga dibagi median deret toko-bahan ±3 minggu (dua sisi; QA retrospektif)", "rasio", "kosong bila tidak bisa dihitung", "", S_PIPE),
        "jendela_outlier": ("penuh / tepi_awal / tepi_akhir. tepi_akhir = hanya tetangga masa lalu; flag SEMENTARA", "-", "-", "", S_PIPE),
        "flag_outlier_kausal": ("Flag outlier memakai 6 minggu SEBELUMNYA saja; dipakai untuk fitur model (bebas data masa depan)", "boolean", "False bila riwayat < 3 titik", "", S_PIPE),
        "rasio_ke_median_kausal": ("Harga dibagi median 6 minggu sebelumnya", "rasio", "kosong bila riwayat < 3 titik", "", S_PIPE),
        "flag_tanggal_ambigu": ("True bila tanggal angka bisa dibaca hari-bulan ATAU bulan-hari (hari & bulan <= 12)", "boolean", "-", "", S_PIPE),
        "harga_sumber": ("Teks harga asli", "-", "-", "", S_MENTAH),
        "tanggal_sumber": ("Teks/serial tanggal asli", "-", "-", "", S_MENTAH),
        "aturan_tanggal": ("Aturan parsing tanggal yang dipakai", "-", "-", "", S_PIPE),
        "sumber_data": ("Asal entri", "-", "-", "", S_PIPE), "is_dummy": ("True = sintetis", "boolean", "-", "", S_PIPE),
        "sumber_baris_excel": ("Nomor baris mentah", "-", "-", "", S_PIPE),
        "sumber_baris_excel_digabung": ("Baris mentah yang digabung karena duplikat identik", "-", "-", "", S_PIPE),
    },
    "penawaran_terkini": {
        "_grain": "1 baris = 1 pasangan (id_toko, id_bahan): observasi terakhir + harga valid terakhir",
        "id_toko": ("ID toko", "-", "tidak boleh kosong", "PK1, FK toko", S_PIPE),
        "id_bahan": ("ID bahan", "-", "tidak boleh kosong", "PK2, FK katalog_bahan", S_PIPE),
        "nama_toko": ("Nama toko", "-", "-", "", S_PIPE), "nama_bahan": ("Nama bahan", "-", "-", "", S_PIPE),
        "tanggal_observasi_terakhir": ("Tanggal penawaran terakhir pasangan ini", "tanggal", "-", "", S_PIPE),
        "ketersediaan_observasi_terakhir": ("Status stok yang dilaporkan di observasi terakhir. SATU-SATUNYA kolom ketersediaan untuk tampilan", "-", "kosong = tidak diketahui", "", S_PIPE),
        "harga_observasi_terakhir": ("Harga di observasi terakhir (bisa kosong atau outlier)", "Rp per satuan_harga", "kosong = tidak tercatat", "", S_PIPE),
        "flag_outlier_observasi_terakhir": ("Harga observasi terakhir ditandai outlier", "boolean", "-", "", S_PIPE),
        "jendela_outlier_observasi_terakhir": ("Selalu tepi_akhir untuk minggu terakhir: flag sementara", "-", "-", "", S_PIPE),
        "status_harga": ("TERBARU_VALID / FALLBACK_HISTORIS_OUTLIER / FALLBACK_HISTORIS_HARGA_KOSONG / TIDAK_ADA_HARGA_VALID", "-", "-", "", S_PIPE),
        "is_fallback_historis": ("True bila harga diambil dari observasi lebih lama. BUKAN harga terkini terverifikasi", "boolean", "-", "", S_PIPE),
        "tanggal_harga": ("Tanggal observasi asal harga yang ditampilkan", "tanggal", "kosong bila tidak ada harga valid", "", S_PIPE),
        "umur_harga_hari": ("tanggal_observasi_terakhir - tanggal_harga", "hari", "kosong bila tidak ada harga valid", "", S_PIPE),
        "harga_per_satuan": ("Harga PENAWARAN valid terakhir per satuan_harga (bukan pengeluaran)", "Rp per satuan_harga", "kosong bila tidak ada", "", S_PIPE),
        "satuan_harga": ("Satuan harga penawaran", "-", "-", "", S_PIPE),
        "faktor_ke_satuan_baku": ("1 satuan_harga = faktor x satuan_baku", "-", "kosong bila konversi tidak sah", "", S_PIPE),
        "harga_per_satuan_baku": ("Harga valid terakhir per satuan baku", "Rp per satuan_baku", "kosong bila harga/konversi tidak ada", "", S_PIPE),
        "satuan_baku": ("Satuan baku bahan", "-", "-", "", S_PIPE),
        "ketersediaan_saat_harga": ("Status stok pada tanggal_harga (bukan status hari ini)", "-", "-", "", S_PIPE),
        "catatan_harga": ("Penjelasan untuk tampilan bila fallback / tanpa harga", "-", "kosong bila TERBARU_VALID", "", S_PIPE),
        "sumber_baris_excel_observasi": ("Baris mentah observasi terakhir", "-", "-", "", S_PIPE),
        "sumber_baris_excel_harga": ("Baris mentah asal harga", "-", "kosong bila tidak ada harga valid", "", S_PIPE),
        "sumber_data": ("Asal entri", "-", "-", "", S_PIPE), "is_dummy": ("True = sintetis", "boolean", "-", "", S_PIPE),
    },
    "kasus_uji_draft": {
        "_grain": "1 baris = 1 kandidat jawaban (resep/bahan) untuk 1 case_id. 45 case_id, 304 baris. KUNCI EVALUASI: tidak dibersihkan",
        "sumber_baris_excel": ("Nomor baris mentah", "-", "-", "PK", S_MENTAH),
        "case_id": ("ID kasus uji (bukan unik per baris)", "-", "-", "", S_MENTAH),
        "pesan_koki": ("Pesan masukan koki", "-", "-", "", S_MENTAH),
        "expected_recipe_id": ("Resep yang diharapkan dikenali", "-", "kosong bila bukan berbasis resep", "FK resep_standar", S_MENTAH),
        "expected_id_bahan": ("Bahan yang diharapkan", "-", "kosong untuk status *_TIDAK_ADA / AMBIGU_MENU", "FK katalog_bahan", S_MENTAH),
        "expected_jumlah": ("Jumlah yang diharapkan (satuan baku)", "satuan baku", "kosong bila jumlah tidak jelas", "", S_MENTAH),
        "expected_satuan": ("Satuan expected_jumlah", "-", "-", "", S_MENTAH),
        "expected_status": ("OK / AMBIGU_* / JUMLAH_TIDAK_JELAS / *_TIDAK_ADA / TIDAK_ADA_SUPPLIER", "-", "-", "", S_MENTAH),
        "is_synthetic": ("Selalu True", "boolean", "-", "", S_PIPE),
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
    "ledger_item_belanja": {
        "_grain": ("1 baris = 1 VERSI isi satu request_item_id. Paling banyak satu versi aktif per request_item_id; "
                   "KPI hanya membaca versi aktif. Isi berubah -> baris baru aktif, baris lama dinonaktifkan (tidak "
                   "dihapus). Isi sama atau file sama -> tidak ada baris baru. Contoh di sini dari fixture uji"),
        "request_id": ("ID permintaan", "-", "tidak boleh kosong", "", S_CSV),
        "request_item_id": ("ID item permintaan; kunci pembaruan", "-", "tidak boleh kosong", "PK1", S_CSV),
        "id_bahan": ("ID bahan (nama kontrak: kode_bahan)", "-", "tidak boleh kosong", "FK katalog_bahan", S_CSV),
        "satuan_baku": ("Satuan kuantitas & harga; harus sama dengan katalog (nama kontrak: satuan)", "-", "tidak boleh kosong", "", S_CSV),
        "waktu_permintaan": ("Waktu koki mengajukan; basis filter tanggal", "datetime WIB", "tidak boleh kosong", "", S_CSV),
        "kuantitas_diminta": ("Kuantitas yang diminta, harus > 0", "satuan_baku", "tidak boleh kosong", "", S_CSV),
        "status": ("TERBELI_PENUH / TERBELI_SEBAGIAN / GAGAL / PENDING (nama kontrak: status_item)", "-", "tidak boleh kosong", "", S_CSV),
        "kuantitas_dibeli": ("Kuantitas terbeli; 0 = gagal", "satuan_baku", "kosong = PENDING", "", S_CSV),
        "harga_aktual_per_satuan": ("Harga beli realisasi per satuan baku; 0 ditolak (nama kontrak: harga_beli_aktual_per_satuan)", "Rp per satuan_baku", "kosong = tidak diketahui, bukan 0", "", S_CSV),
        "total_biaya_aktual": ("kuantitas_dibeli x harga (toleransi Rp1)", "Rp", "kosong bila harga tidak diketahui", "", S_CSV),
        "id_toko_aktual": ("Toko tempat membeli (nama kontrak: kode_toko_aktual)", "-", "boleh kosong", "FK toko", S_CSV),
        "alasan_ketidakpenuhan": ("Alasan tidak terpenuhi (nama kontrak: alasan_tidak_penuh)", "-", "boleh kosong", "", S_CSV),
        "waktu_pembelian": ("Waktu pembelian; belum divalidasi formatnya", "datetime WIB", "boleh kosong", "", S_CSV),
        "batch_id": ("Nama file + 10 karakter awal sha256", "-", "tidak boleh kosong", "", S_IMPOR),
        "file_sha256": ("Sidik jari isi file; file yang sama tidak diimpor dua kali", "-", "tidak boleh kosong", "PK2", S_IMPOR),
        "diimpor_pada": ("Waktu impor menurut jam komputer", "datetime lokal", "tidak boleh kosong", "", S_IMPOR),
        "sumber_data": ("Asal batch, diisi pengunggah", "-", "tidak boleh kosong", "", S_IMPOR),
        "is_simulasi": ("True = uji/simulasi, False = data lapangan. Satu ledger tidak boleh campur", "boolean", "tidak boleh kosong", "", S_IMPOR),
        "aktif": ("True = versi yang dipakai KPI", "boolean", "tidak boleh kosong", "", S_IMPOR),
        "digantikan_oleh_batch": ("batch_id yang menggantikan versi ini", "-", "kosong bila masih aktif", "", S_IMPOR),
    },
}


def build(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    missing_tables = [t for t in tables if t not in SPEC]
    if missing_tables:
        raise ValueError(f"Tabel belum punya kamus data: {missing_tables}")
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
            stale = [c for c in spec if c != "_grain" and c not in df.columns]
            if stale:
                raise ValueError(f"Kamus data {table} memuat kolom yang tidak ada lagi: {stale}")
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
