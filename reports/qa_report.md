# Laporan QA Cleaning Data Sultaf

Dibuat otomatis: 2026-12-04T17:34:16+07:00. Input: `dataset_sintetis_sultaf_jogja_MENTAH.xlsx` (sha256 `d4b564a006eddb3d...`).
Workbook mentah hanya dibaca, tidak diubah. **Seluruh data sintetis; histori belanja = simulasi.**

## 1. Rekonsiliasi baris mentah -> tabel bersih

Setiap baris mentah punya status di `data/review/lineage_baris_mentah.csv`. `selisih` = mentah - (dipertahankan + duplikat + dikeluarkan) dan harus 0.

| sheet_mentah | baris_mentah | dipertahankan | duplikat_identik_digabung | duplikat_bertentangan_tidak_dipakai | dikeluarkan | alasan_dikeluarkan | tidak_terlacak | baris_tabel_bersih | selisih | cocok |
|---|---|---|---|---|---|---|---|---|---|---|
| Katalog Bahan | 64 | 61 | 3 | 0 | 0 | - | 0 | 61 | 0 | True |
| Resep Standar | 22 | 20 | 2 | 0 | 0 | - | 0 | 20 | 0 | True |
| Komposisi Resep | 217 | 211 | 6 | 0 | 0 | - | 0 | 211 | 0 | True |
| Supplier dan Penawaran | 23339 | 23108 | 231 | 0 | 0 | - | 0 | 23108 | 0 | True |
| Kalimat Intent Berlabel | 595 | 578 | 17 | 0 | 0 | - | 0 | 578 | 0 | True |
| Kasus Uji Draft Belanja | 304 | 304 | 0 | 0 | 0 | - | 0 | 304 | 0 | True |

Tabel turunan (bukan 1 baris mentah = 1 baris bersih): `toko` (16 id unik dari sheet penawaran), `penawaran_terkini` (1 baris per pasangan toko-bahan).
Status harga `penawaran_terkini`: {'TERBARU_VALID': 405, 'FALLBACK_HISTORIS_HARGA_KOSONG': 28, 'FALLBACK_HISTORIS_OUTLIER': 3}. FALLBACK = harga lama, bukan harga terkini terverifikasi.

## 2. Perubahan otomatis (cleaning log)

| sheet | kode_perubahan | jumlah_baris | detail |
|---|---|---|---|
| Katalog Bahan | nama_dirapikan | 12 | spasi/karakter nyasar di tepi dibuang; nama SELURUH kapital/kecil diubah ke huruf kalimat |
| Katalog Bahan | alias_diseragamkan | 13 | pemisah alias ',', '/', ' / ' diganti '\|' dan huruf kecil |
| Katalog Bahan | satuan_diseragamkan | 21 | g/gr/gram/G/Gram -> g; ml/mL/mili -> ml; Lembar -> lembar |
| Katalog Bahan | is_dummy_diseragamkan | 63 | Y/Ya/Yes/1/TRUE -> True |
| Katalog Bahan | duplikat_dihapus | 3 | kunci ['id_bahan']: 3 baris duplikat digabung (0 grup bertentangan) |
| Resep Standar | nama_menu_dirapikan | 3 | spasi tepi, garis bawah nyasar, nama kapital semua -> Huruf Judul |
| Resep Standar | porsi_teks_diparse | 8 | '10 porsi'/'10 pax' -> 10 |
| Resep Standar | duplikat_dihapus | 2 | kunci ['recipe_id']: 2 baris duplikat digabung (0 grup bertentangan) |
| Komposisi Resep | jumlah_berunit_diparse | 25 | angka seperti '0.5 kg' dipisah dan dikonversi ke satuan baku |
| Komposisi Resep | duplikat_dihapus | 6 | kunci ['recipe_id', 'id_bahan']: 6 baris duplikat digabung (0 grup bertentangan) |
| Supplier dan Penawaran | varian_nama_toko_digabung | 944 | varian huruf besar/kecil, spasi, '...', '/' pada nama toko disatukan per id_toko |
| Supplier dan Penawaran | harga_teks_diparse | 12280 | 'Rp 55.000', 'Rp55,000', '55rb', '55000.00' -> angka Rupiah |
| Supplier dan Penawaran | harga_nol_jadi_kosong | 290 | harga 0 diperlakukan tidak diketahui, bukan gratis |
| Supplier dan Penawaran | harga_kosong_tetap_kosong | 889 | '-', 'N/a', kosong -> NaN (tidak diisi 0) |
| Supplier dan Penawaran | ketersediaan_diseragamkan | 23223 | ada/ready/Y/tersedia -> tersedia; limited/sedikit -> terbatas; N/kosong/out of stock -> habis |
| Supplier dan Penawaran | ketersediaan_tidak_diketahui | 116 | '?', 'N/a', kosong -> NaN |
| Supplier dan Penawaran | tanggal_campuran_diparse | 23339 | serial Excel, YYYY-MM-DD, YYYY/MM/DD, DD/MM/YYYY, DD-MM-YYYY, DD Mon YYYY -> tanggal |
| Supplier dan Penawaran | duplikat_dihapus | 231 | kunci ['id_toko', 'id_bahan', 'tanggal']: 231 baris duplikat digabung (0 grup bertentangan) |
| Supplier dan Penawaran | tersedia_tanpa_harga | 318 | stok tersedia/terbatas tetapi harga tidak tercatat; harga tetap kosong |
| Kalimat Intent Berlabel | label_diseragamkan | 71 | huruf besar, spasi, spasi di akhir -> snake_case kecil (isi label tidak diubah) |
| Kalimat Intent Berlabel | duplikat_dihapus | 17 | kunci ['text']: 17 baris duplikat digabung (0 grup bertentangan) |

## 3. Baris yang perlu review

Total entri review: **126**. File lengkap: `data/review/review_queue.csv`.

| sheet | kode_isu | jumlah |
|---|---|---|
| Katalog Bahan | is_dummy_kosong | 1 |
| Katalog Bahan | spesifikasi_kosong | 2 |
| Komposisi Resep | konversi_tidak_sah | 1 |
| Komposisi Resep | satuan_di_jumlah_beda_kolom | 9 |
| Komposisi Resep | satuan_kosong | 7 |
| Supplier dan Penawaran | harga_outlier | 104 |
| Supplier dan Penawaran | konversi_tidak_sah | 2 |

## 4. Audit tanggal ambigu

```json
{
  "baris_tanggal_angka_ambigu": 2912,
  "bacaan_alternatif_bulan_hari_jatuh_di_kalender_penawaran": 0,
  "bacaan_alternatif_jatuh_hari_senin": 0,
  "tanggal_terpakai_bukan_senin": 0,
  "jumlah_tanggal_unik": 53,
  "aturan_tanggal": {
    "iso_ymd": 7855,
    "dmy_angka": 7813,
    "datetime_excel": 3841,
    "dmy_nama_bulan": 3830
  }
}
```
Tanggal angka dibaca hari-bulan-tahun. Bukti: semua tanggal hasil parsing jatuh hari Senin dan membentuk kalender 53 minggu; tidak satu pun bacaan alternatif bulan-hari jatuh di kalender itu.

## 5. Kunci dan relasi

| relasi | baris_dicek | baris_putus |
|---|---|---|
| komposisi_resep.recipe_id -> resep_standar | 211 | 0 |
| komposisi_resep.id_bahan -> katalog_bahan | 211 | 0 |
| riwayat_penawaran.id_bahan -> katalog_bahan | 23108 | 0 |
| riwayat_penawaran.id_toko -> toko | 23108 | 0 |
| penawaran_terkini.(id_toko,id_bahan) -> riwayat | 436 | 0 |
| kasus_uji.expected_id_bahan -> katalog_bahan | 293 | 0 |
| kasus_uji.expected_recipe_id -> resep_standar | 280 | 0 |
| histori_simulasi.id_bahan -> katalog_bahan | 4405 | 0 |
| histori_simulasi.id_toko_aktual -> toko | 4180 | 0 |
| kunci unik katalog_bahan ('id_bahan',) | 61 | 0 |
| kunci unik resep_standar ('recipe_id',) | 20 | 0 |
| kunci unik komposisi_resep ('recipe_id', 'id_bahan') | 211 | 0 |
| kunci unik toko ('id_toko',) | 16 | 0 |
| kunci unik riwayat_penawaran ('id_toko', 'id_bahan', 'tanggal_harga') | 23108 | 0 |
| kunci unik penawaran_terkini ('id_toko', 'id_bahan') | 436 | 0 |
| kunci unik intent_berlabel ('text',) | 578 | 0 |
| kunci unik kasus_uji_draft ('sumber_baris_excel',) | 304 | 0 |
| kunci unik histori_simulasi request_item_id | 4405 | 0 |

## 6. Rekonsiliasi kasus uji Gen AI (304 baris, tidak ada yang dibuang)

| kelompok_evaluasi | hasil | baris | case_id_unik |
|---|---|---|---|
| A_OK_RESEP | COCOK | 272 | 24 |
| A_OK_RESEP | TIDAK_COCOK | 1 | 1 |
| B_OK_BAHAN_LANGSUNG | COCOK | 7 | 6 |
| B_OK_BAHAN_LANGSUNG | TIDAK_BISA_DIVERIFIKASI | 1 | 1 |
| C_STATUS_NON_OK | KONSISTEN | 23 | 14 |

Baris yang tidak COCOK/KONSISTEN:

| case_id | pesan_koki | expected_status | kelompok_evaluasi | hasil | alasan |
|---|---|---|---|---|---|
| TC009 | shawarma ayam 30 porsi tolong hitungin | OK | A_OK_RESEP | TIDAK_COCOK | komposisi bersih kosong/tidak ada untuk pasangan resep-bahan ini (lihat review_queue) |
| TC027 | butuh telur 2 kg | OK | B_OK_BAHAN_LANGSUNG | TIDAK_BISA_DIVERIFIKASI | kunci butuh konversi kg -> butir yang tidak sah tanpa faktor kemasan (kunci menyiratkan 16 butir/kg); konversi ini DITOLAK supervisor |

## 7. Pembanding dengan v1 (validasi terhadap referensi, BUKAN evaluasi independen)

v1 hanya pembanding. Pipeline tidak memakai nilai v1 kecuali enrichment kategori & atribut toko (lewat `config/`, lihat `config/PROVENANCE.json`). Angka deteksi outlier di sini in-sample: aturan disesuaikan sambil melihat label v1. Evaluasi independen ada di bagian 8.

| tabel | pemeriksaan | dibandingkan | sama | beda | persen_sama | catatan |
|---|---|---|---|---|---|---|
| katalog_bahan | jumlah baris | 1 | 1 | 0 | 100.0 | bersih=61, v1=61 |
| katalog_bahan | nama_bahan | 61 | 61 | 0 | 100.0 |  |
| katalog_bahan | alias_nama | 61 | 61 | 0 | 100.0 |  |
| katalog_bahan | spesifikasi | 61 | 59 | 2 | 96.72 |  |
| katalog_bahan | satuan_baku | 61 | 61 | 0 | 100.0 |  |
| resep_standar | jumlah baris | 1 | 1 | 0 | 100.0 | bersih=20, v1=20 |
| resep_standar | nama_menu | 20 | 20 | 0 | 100.0 |  |
| resep_standar | porsi_dasar | 20 | 20 | 0 | 100.0 |  |
| komposisi_resep | kunci (recipe_id,id_bahan) sama | 211 | 211 | 0 | 100.0 |  |
| komposisi_resep | jumlah (satuan baku) | 211 | 210 | 1 | 99.53 | beda = baris yang sengaja dibiarkan kosong/di-review |
| toko | nama_toko | 16 | 16 | 0 | 100.0 |  |
| riwayat_penawaran | jumlah baris | 1 | 1 | 0 | 100.0 | bersih=23108, v1=23108 |
| riwayat_penawaran | kunci (toko,bahan,tanggal) sama | 23108 | 23108 | 0 | 100.0 |  |
| riwayat_penawaran | harga_per_satuan (NaN=NaN dihitung sama) | 23108 | 23108 | 0 | 100.0 |  |
| riwayat_penawaran | ketersediaan (NaN=NaN dihitung sama) | 23108 | 23108 | 0 | 100.0 |  |
| riwayat_penawaran | harga_per_satuan_baku | 23108 | 22448 | 660 | 97.14 | beda yang diharapkan: telur (kg->butir) & roti pita (pak->lembar) sengaja kosong |
| riwayat_penawaran | deteksi outlier vs label v1 (in-sample, optimistis) | 104 | 104 | 0 | 100.0 | TP=104, FP=0, FN=0, precision=1.000 |
| penawaran_terkini | pasangan (toko,bahan) sama | 436 | 433 | 3 | 99.31 | bersih=436, v1=433; hanya di bersih=[('T04', 'B009'), ('T12', 'B034'), ('T13', 'B050')], hanya di v1=[]. Beda aturan (disetujui supervisor): v1 membuang pasangan yang baris terakhirnya outlier; pipeline ini tetap menampilkan observasi terakhir dan memakai harga valid sebelumnya dengan status_harga=FALLBACK_HISTORIS_* (bukan harga terkini terverifikasi) |
| intent_berlabel | teks sama | 578 | 578 | 0 | 100.0 | bersih=578, v1=578 |
| intent_berlabel | label | 578 | 578 | 0 | 100.0 |  |

Detail per baris: `reports/perbandingan_v1_detail.xlsx`.

## 8. Evaluasi independen detektor outlier

Ground truth = anomali yang disuntikkan (bukan label v1). `seri_sintetis_baru` memakai seed yang belum pernah dipakai; anomali x1,5 dan x0,5 sengaja di bawah ambang.

| skenario | varian | kelompok | diharapkan_tertangkap | n | tertangkap | recall_pct |
|---|---|---|---|---|---|---|
| seri_sintetis_baru | dua_sisi (cleaning) | bagi_10_kurang_nol | True | 88 | 88 | 100.0 |
| seri_sintetis_baru | dua_sisi (cleaning) | bagi_2_di_bawah_ambang | False | 87 | 0 | 0.0 |
| seri_sintetis_baru | dua_sisi (cleaning) | bagi_3 | True | 88 | 88 | 100.0 |
| seri_sintetis_baru | dua_sisi (cleaning) | kali_10_dua_berurutan | True | 40 | 40 | 100.0 |
| seri_sintetis_baru | dua_sisi (cleaning) | kali_10_salah_ketik_nol | True | 88 | 88 | 100.0 |
| seri_sintetis_baru | dua_sisi (cleaning) | kali_1_5_di_bawah_ambang | False | 88 | 0 | 0.0 |
| seri_sintetis_baru | dua_sisi (cleaning) | kali_2_5 | True | 88 | 88 | 100.0 |
| seri_sintetis_baru | dua_sisi (cleaning) | kali_3 | True | 88 | 88 | 100.0 |
| seri_sintetis_baru | dua_sisi (cleaning) | posisi:penuh (anomali yang diharapkan tertangkap) | True | 432 | 432 | 100.0 |
| seri_sintetis_baru | dua_sisi (cleaning) | posisi:tepi_akhir (anomali yang diharapkan tertangkap) | True | 26 | 26 | 100.0 |
| seri_sintetis_baru | dua_sisi (cleaning) | posisi:tepi_awal (anomali yang diharapkan tertangkap) | True | 22 | 22 | 100.0 |
| seri_sintetis_baru | dua_sisi (cleaning) | titik bersih (alarm palsu) | False | 19872 | 3 | 0.02 |
| seri_sintetis_baru | dua_sisi (cleaning) | PRECISION semua flag |  | 483 | 480 | 99.4 |
| seri_sintetis_baru | kausal (fitur/real-time) | bagi_10_kurang_nol | True | 88 | 82 | 93.2 |
| seri_sintetis_baru | kausal (fitur/real-time) | bagi_2_di_bawah_ambang | False | 87 | 0 | 0.0 |
| seri_sintetis_baru | kausal (fitur/real-time) | bagi_3 | True | 88 | 87 | 98.9 |
| seri_sintetis_baru | kausal (fitur/real-time) | kali_10_dua_berurutan | True | 40 | 40 | 100.0 |
| seri_sintetis_baru | kausal (fitur/real-time) | kali_10_salah_ketik_nol | True | 88 | 80 | 90.9 |
| seri_sintetis_baru | kausal (fitur/real-time) | kali_1_5_di_bawah_ambang | False | 88 | 0 | 0.0 |
| seri_sintetis_baru | kausal (fitur/real-time) | kali_2_5 | True | 88 | 86 | 97.7 |
| seri_sintetis_baru | kausal (fitur/real-time) | kali_3 | True | 88 | 82 | 93.2 |
| seri_sintetis_baru | kausal (fitur/real-time) | posisi:penuh (anomali yang diharapkan tertangkap) | True | 432 | 431 | 99.8 |
| seri_sintetis_baru | kausal (fitur/real-time) | posisi:tepi_akhir (anomali yang diharapkan tertangkap) | True | 26 | 26 | 100.0 |
| seri_sintetis_baru | kausal (fitur/real-time) | posisi:tepi_awal (anomali yang diharapkan tertangkap) | True | 22 | 0 | 0.0 |
| seri_sintetis_baru | kausal (fitur/real-time) | titik bersih (alarm palsu) | False | 19872 | 3 | 0.02 |
| seri_sintetis_baru | kausal (fitur/real-time) | PRECISION semua flag |  | 460 | 457 | 99.3 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | bagi_10_kurang_nol | True | 94 | 94 | 100.0 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | bagi_2_di_bawah_ambang | False | 93 | 0 | 0.0 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | bagi_3 | True | 93 | 93 | 100.0 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | kali_10_dua_berurutan | True | 42 | 42 | 100.0 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | kali_10_salah_ketik_nol | True | 94 | 94 | 100.0 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | kali_1_5_di_bawah_ambang | False | 93 | 0 | 0.0 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | kali_2_5 | True | 94 | 94 | 100.0 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | kali_3 | True | 94 | 94 | 100.0 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | posisi:penuh (anomali yang diharapkan tertangkap) | True | 452 | 452 | 100.0 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | posisi:tepi_akhir (anomali yang diharapkan tertangkap) | True | 29 | 29 | 100.0 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | posisi:tepi_awal (anomali yang diharapkan tertangkap) | True | 30 | 30 | 100.0 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | titik bersih (alarm palsu) | False | 21141 | 5 | 0.02 |
| injeksi_ke_riwayat_bersih | dua_sisi (cleaning) | PRECISION semua flag |  | 516 | 511 | 99.0 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | bagi_10_kurang_nol | True | 94 | 88 | 93.6 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | bagi_2_di_bawah_ambang | False | 93 | 2 | 2.2 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | bagi_3 | True | 93 | 85 | 91.4 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | kali_10_dua_berurutan | True | 42 | 42 | 100.0 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | kali_10_salah_ketik_nol | True | 94 | 89 | 94.7 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | kali_1_5_di_bawah_ambang | False | 93 | 1 | 1.1 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | kali_2_5 | True | 94 | 88 | 93.6 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | kali_3 | True | 94 | 87 | 92.6 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | posisi:penuh (anomali yang diharapkan tertangkap) | True | 452 | 450 | 99.6 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | posisi:tepi_akhir (anomali yang diharapkan tertangkap) | True | 29 | 29 | 100.0 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | posisi:tepi_awal (anomali yang diharapkan tertangkap) | True | 30 | 0 | 0.0 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | titik bersih (alarm palsu) | False | 21141 | 2 | 0.01 |
| injeksi_ke_riwayat_bersih | kausal (fitur/real-time) | PRECISION semua flag |  | 484 | 482 | 99.6 |

Sensitivitas ambang (seri sintetis baru, varian dua sisi):

| ambang_atas | ambang_bawah | dipakai_pipeline | recall_semua_anomali_pct | recall_anomali_besar_pct | alarm_palsu | precision_pct |
|---|---|---|---|---|---|---|
| 1.5 | 0.67 | False | 91.6 | 100.0 | 8 | 98.7 |
| 2.0 | 0.4 | True | 73.3 | 100.0 | 3 | 99.4 |
| 3.0 | 0.33 | False | 44.3 | 60.4 | 2 | 99.3 |

## 9. Dataset FR-09: audit kebocoran

```json
{
  "baris_sampel": 300,
  "fitur_cocok_dengan_hitung_ulang_data_masa_lalu": {
    "lag_1_sama": 300,
    "lag_2_sama": 300,
    "rata2_4_sama": 300,
    "harga_minggu_lalu_sama": 300
  },
  "semua_fitur_bebas_data_masa_depan": true,
  "metode_phase1_flag_dua_sisi_beda_saat_data_dipotong": 0,
  "train_sebelum_test": true,
  "minggu_tidak_lengkap_di_train_test": 0,
  "pct_minggu_test": 21.2
}
```
Baris per split: {'train': 2173, 'test': 583, 'dikecualikan_minggu_tidak_lengkap': 53}. Detail: `reports/audit_kebocoran_fr09.csv`, `outputs/fr09/fr09_spesifikasi.json`.

## 10. Histori belanja simulasi

4405 item dari 181 permintaan. Seed 20261204. Lolos `kpi.validasi_item`.

| status | jumlah |
|---|---|
| TERBELI_PENUH | 3850 |
| TERBELI_SEBAGIAN | 330 |
| GAGAL | 207 |
| PENDING | 18 |

## 11. Ringkasan output integrasi

```json
{
  "ringkasan": {
    "total_pengeluaran_tercatat_idr": 369397389.0,
    "item_total": 4405,
    "item_pending": 18,
    "item_selesai": 4387,
    "item_terbeli": 4180,
    "item_terbeli_dengan_harga": 3795,
    "item_terbeli_tanpa_harga": 385,
    "cakupan_harga_pct": 90.8,
    "pct_terpenuhi_penuh": 87.8,
    "pct_tidak_terpenuhi_penuh": 12.2,
    "pct_terbeli_sebagian": 7.5,
    "pct_gagal": 4.7
  },
  "n_prioritas": 11,
  "n_belum_terpenuhi_14_hari": 45,
  "penawaran_terkini": {
    "pasangan": 436,
    "status_harga": {
      "TERBARU_VALID": 405,
      "FALLBACK_HISTORIS_HARGA_KOSONG": 28,
      "FALLBACK_HISTORIS_OUTLIER": 3
    }
  }
}
```
