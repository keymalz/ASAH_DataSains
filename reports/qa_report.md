# Laporan QA Cleaning Data Sultaf

Dibuat otomatis: 2026-12-04T16:49:40+07:00. Input: `dataset_sintetis_sultaf_jogja_MENTAH.xlsx` (sha256 `d4b564a006eddb3d...`).
Workbook mentah hanya dibaca, tidak diubah. **Seluruh data sintetis; histori belanja = simulasi.**

## 1. Jumlah masuk dan keluar

| sheet_mentah | baris_masuk | tabel_bersih | baris_keluar | duplikat_digabung | entri_review |
|---|---|---|---|---|---|
| Katalog Bahan | 64 | katalog_bahan | 61 | 3 | 3 |
| Resep Standar | 22 | resep_standar | 20 | 2 | 0 |
| Komposisi Resep | 217 | komposisi_resep | 211 | 6 | 17 |
| Supplier dan Penawaran | 23339 | riwayat_penawaran | 23108 | 231 | 106 |
| Supplier dan Penawaran | 23339 | toko | 16 |  |  |
| Supplier dan Penawaran | 23339 | penawaran_terkini | 436 |  |  |
| Kalimat Intent Berlabel | 595 | intent_berlabel | 578 | 17 | 0 |
| Kasus Uji Draft Belanja | 304 | kasus_uji_draft | 304 | 0 | 0 |

Catatan: `toko` diturunkan dari sheet penawaran (16 ID toko unik). `penawaran_terkini` = baris valid terbaru per pasangan toko-bahan.
Duplikat pada penawaran dihitung dengan kunci (id_toko, id_bahan, tanggal_harga): riwayat tanggal berbeda TIDAK dihapus.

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

## 4. Kunci dan relasi

| relasi | baris_dicek | baris_putus |
|---|---|---|
| komposisi_resep.recipe_id -> resep_standar | 211 | 0 |
| komposisi_resep.id_bahan -> katalog_bahan | 211 | 0 |
| riwayat_penawaran.id_bahan -> katalog_bahan | 23108 | 0 |
| riwayat_penawaran.id_toko -> toko | 23108 | 0 |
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
| kunci unik histori_simulasi request_item_id | 4405 | 0 |

## 5. Verifikasi kasus uji Gen AI terhadap komposisi bersih

Kasus OK berbasis resep yang dicek: 273; cocok: 272. Rumus: komposisi_bersih x porsi_pesan / porsi_dasar. Yang tidak cocok:

| case_id | recipe_id | id_bahan | n_porsi | expected_jumlah | hasil_dari_data_bersih | cocok |
|---|---|---|---|---|---|---|
| TC009 | R009 | B056 | 30 | 30.0 |  | False |

## 6. Pembanding dengan v1 (referensi hasil cleaning)

v1 hanya pembanding. Pipeline tidak memakai nilai v1 kecuali enrichment kategori & atribut toko.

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
| riwayat_penawaran | deteksi outlier: label v1 tertangkap (recall) | 104 | 104 | 0 | 100.0 | TP=104, FP=0, FN=0, precision=1.000 |
| penawaran_terkini | pasangan (toko,bahan) sama | 436 | 433 | 3 | 99.31 | bersih=436, v1=433; hanya di bersih=[('T04', 'B009'), ('T12', 'B034'), ('T13', 'B050')], hanya di v1=[]. Beda aturan: v1 membuang pasangan yang baris terakhirnya outlier; pipeline ini memakai baris valid sebelumnya (tanggal tetap ditampilkan) |
| intent_berlabel | teks sama | 578 | 578 | 0 | 100.0 | bersih=578, v1=578 |
| intent_berlabel | label | 578 | 578 | 0 | 100.0 |  |

Detail per baris: `reports/perbandingan_v1_detail.xlsx`.

## 7. Histori belanja simulasi

4405 item dari 181 permintaan. Seed 20261204.

| status | jumlah |
|---|---|
| TERBELI_PENUH | 3850 |
| TERBELI_SEBAGIAN | 330 |
| GAGAL | 207 |
| PENDING | 18 |

## 8. Ringkasan output integrasi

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
    "pct_gagal": 4.7
  },
  "n_prioritas": 11,
  "n_belum_terpenuhi_14_hari": 45
}
```
