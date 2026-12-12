# Kamus Data DS Sultaf

Dibuat otomatis oleh `run_pipeline.py` pada 2026-12-12T17:50:33+07:00. Arti kolom ditulis manual di `src/sultaf_ds/dictionary.py`; tipe, contoh, dan % kosong diambil dari data hasil run ini.

**Semua tabel dan contoh berisi data SINTETIS/SIMULASI/UJI.** Kolom `is_dummy` / `is_simulasi` wajib ikut ditampilkan bila data dipakai di web. `ledger_item_belanja` di komputer pengguna bisa berisi data lapangan (`is_simulasi = False`); ledger itu tidak masuk git.

## katalog_bahan

Grain: 1 baris = 1 bahan baku (ID internal stabil)

| kolom | arti | tipe | satuan | contoh | pct_kosong | aturan_kosong | kunci | sumber |
|---|---|---|---|---|---|---|---|---|
| id_bahan | ID internal bahan, format Bnnn | teks | - | B001 | 0.0 | tidak boleh kosong | PK | dataset_sintetis_sultaf_jogja_MENTAH.xlsx / Katalog Bahan |
| nama_bahan | Nama bahan baku yang ditampilkan | teks | - | Beras basmati | 0.0 | tidak boleh kosong |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| alias_nama | Nama lain/sebutan pasar, dipisah '\|', huruf kecil. Dipakai pencarian & Gen AI | teks | - | basmati\|beras india\|beras panjang\|nasi basmati | 0.0 | boleh kosong |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| spesifikasi | Spesifikasi yang harus dicek staf saat membeli | teks | - | Long grain, impor India/Pakistan, kemasan 1-5 kg | 3.3 | boleh kosong -> masuk review |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| satuan_baku | Satuan baku untuk kuantitas & harga per satuan (g, ml, butir, lembar) | teks | - | g | 0.0 | tidak boleh kosong |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| dimensi_satuan | Jenis satuan: massa, volume, atau jumlah:<unit>. Konversi hanya sah dalam dimensi yang sama | teks | - | massa | 0.0 | tidak boleh kosong |  | dihitung pipeline |
| kategori | Kelompok bahan (rempah, daging, sayur, ...) | teks | - | bahan_pokok_impor | 0.0 | kosong bila tidak ada di enrichment |  | config/enrichment_*.csv (dari v1, atribut tidak ada di file mentah) |
| sumber_kategori | Asal nilai kategori (provenance enrichment) | teks | - | dataset_sintetis_sultaf_jogja_v1.xlsx sheet katalog_bahan (a | 0.0 | kosong bila enrichment dimatikan |  | config/enrichment_*.csv (dari v1, atribut tidak ada di file mentah) |
| sumber_data | Asal entri | teks | - | SINTETIS_v1 (Claude, 2 Des 2026) | 0.0 | tidak boleh kosong |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| is_dummy | True = data sintetis/demo | boolean | boolean | True | 0.0 | tidak boleh kosong |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| sumber_baris_excel | Nomor baris di sheet mentah (header = baris 1) | integer | - | 2 | 0.0 | - |  | dihitung pipeline |
| sumber_baris_excel_digabung | Semua baris mentah yang digabung karena duplikat | teks | - | 16,17 | 95.1 | kosong bila tidak ada duplikat |  | dihitung pipeline |

## resep_standar

Grain: 1 baris = 1 menu

| kolom | arti | tipe | satuan | contoh | pct_kosong | aturan_kosong | kunci | sumber |
|---|---|---|---|---|---|---|---|---|
| recipe_id | ID resep, format Rnnn | teks | - | R001 | 0.0 | tidak boleh kosong | PK | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| nama_menu | Nama menu | teks | - | Nasi Kebuli Kambing | 0.0 | tidak boleh kosong |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| porsi_dasar | Jumlah porsi yang menjadi dasar komposisi | integer | porsi | 10 | 0.0 | kosong -> review |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| satuan_porsi | Selalu 'porsi' | teks | - | porsi | 0.0 | - |  | dihitung pipeline |
| sumber_data | Asal entri | teks | - | SINTETIS_MENTAH (dataset_sintetis_sultaf_jogja_MENTAH.xlsx) | 0.0 | - |  | dihitung pipeline |
| is_dummy | True = sintetis | boolean | boolean | True | 0.0 | - |  | dihitung pipeline |
| sumber_baris_excel | Nomor baris mentah | integer | - | 2 | 0.0 | - |  | dihitung pipeline |
| sumber_baris_excel_digabung | Baris mentah yang digabung | teks | - | 13,14 | 90.0 | - |  | dihitung pipeline |

## komposisi_resep

Grain: 1 baris = 1 bahan dalam 1 resep

| kolom | arti | tipe | satuan | contoh | pct_kosong | aturan_kosong | kunci | sumber |
|---|---|---|---|---|---|---|---|---|
| recipe_id | ID resep | teks | - | R001 | 0.0 | tidak boleh kosong | PK1, FK resep_standar | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| id_bahan | ID bahan | teks | - | B001 | 0.0 | tidak boleh kosong | PK2, FK katalog_bahan | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| jumlah_untuk_porsi_dasar | Kebutuhan bahan untuk porsi_dasar, SUDAH dalam satuan baku | decimal | satuan_baku | 1000.0 | 0.5 | kosong bila konversi tidak sah -> review |  | dihitung pipeline |
| satuan | Satuan baku bahan (dari katalog) | teks | - | g | 0.0 | - |  | dihitung pipeline |
| jumlah_sumber | Nilai jumlah asli di file mentah, mis. '0.5 kg' | teks | - | 1000 | 0.0 | - |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| satuan_sumber | Nilai kolom satuan asli | teks | - | gram | 2.8 | kosong di sumber |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| flag_cleaning | Kode keputusan cleaning (satuan_di_jumlah_beda_kolom, satuan_kosong_diisi_satuan_baku, konversi_tidak_sah) | teks | - | satuan_kosong_diisi_satuan_baku | 92.9 | kosong = tidak ada isu |  | dihitung pipeline |
| is_dummy | True = sintetis | boolean | boolean | True | 0.0 | - |  | dihitung pipeline |
| sumber_baris_excel | Nomor baris mentah | integer | - | 2 | 0.0 | - |  | dihitung pipeline |
| sumber_baris_excel_digabung | Baris mentah yang digabung | teks | - | 6,7 | 97.2 | - |  | dihitung pipeline |

## toko

Grain: 1 baris = 1 toko/pasar (direktori supplier)

| kolom | arti | tipe | satuan | contoh | pct_kosong | aturan_kosong | kunci | sumber |
|---|---|---|---|---|---|---|---|---|
| id_toko | ID internal toko, format Tnn | teks | - | T01 | 0.0 | tidak boleh kosong | PK | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| nama_toko | Nama toko (varian penulisan disatukan) | teks | - | Pasar Beringharjo | 0.0 | tidak boleh kosong |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| tipe_toko | pasar_tradisional, pasar_induk, swalayan, grosir, toko_timur_tengah | teks | - | pasar_tradisional | 0.0 | - |  | config/enrichment_*.csv (dari v1, atribut tidak ada di file mentah) |
| alamat | Alamat dari sumber publik; belum dicek di lapangan | teks | - | Jl. Pabringan No.1, Gondomanan, Kota Yogyakarta 55122 | 0.0 | - |  | config/enrichment_*.csv (dari v1, atribut tidak ada di file mentah) |
| kecamatan | Kecamatan | teks | - | Gondomanan | 0.0 | - |  | config/enrichment_*.csv (dari v1, atribut tidak ada di file mentah) |
| kab_kota | Kabupaten/kota | teks | - | Kota Yogyakarta | 0.0 | - |  | config/enrichment_*.csv (dari v1, atribut tidak ada di file mentah) |
| link_maps | Link pencarian Google Maps (bukan koordinat) | teks | URL | https://www.google.com/maps/search/?api=1&query=Pasar+Bering | 0.0 | - |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| sumber_alamat | URL sumber publik alamat | teks | URL | https://www.investasiku.id/eduvest/glimpse/pasar-tradisional | 0.0 | - |  | config/enrichment_*.csv (dari v1, atribut tidak ada di file mentah) |
| is_dummy_harga_stok | True = harga & stok toko ini sintetis | boolean | boolean | True | 0.0 | - |  | dihitung pipeline |
| label_data | Label tampilan wajib: data demo | teks | - | DATA DEMO: nama & alamat toko publik, harga/stok sintetis | 0.0 | - |  | dihitung pipeline |
| n_baris_penawaran_mentah | Jumlah baris penawaran mentah toko ini | integer | baris | 1979 | 0.0 | - |  | dihitung pipeline |

## riwayat_penawaran

Grain: 1 baris = penawaran 1 toko untuk 1 bahan pada 1 tanggal (mingguan, Senin). Riwayat TIDAK dihapus

| kolom | arti | tipe | satuan | contoh | pct_kosong | aturan_kosong | kunci | sumber |
|---|---|---|---|---|---|---|---|---|
| id_toko | ID toko | teks | - | T01 | 0.0 | tidak boleh kosong | PK1, FK toko | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| nama_toko | Nama toko | teks | - | Pasar Beringharjo | 0.0 | - |  | dihitung pipeline |
| id_bahan | ID bahan | teks | - | B001 | 0.0 | tidak boleh kosong | PK2, FK katalog_bahan | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| nama_bahan | Nama bahan | teks | - | Beras basmati | 0.0 | - |  | dihitung pipeline |
| tanggal_harga | Tanggal penawaran (format sumber campuran, diasumsikan hari-bulan-tahun) | teks | tanggal | 2025-12-01 | 0.0 | kosong -> baris dikeluarkan | PK3 | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| ketersediaan | tersedia / terbatas / habis | teks | - | tersedia | 0.5 | kosong = tidak diketahui |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| harga_per_satuan | Harga PENAWARAN per satuan_harga (bukan pengeluaran) | decimal | Rp per satuan_harga | 53000.0 | 5.0 | kosong/0/'-' = tidak diketahui (tidak diisi 0) |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| satuan_harga | Satuan harga penawaran (kg, 100g, ons, l, pak, ...) | teks | - | kg | 0.0 | - |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| faktor_ke_satuan_baku | 1 satuan_harga = faktor x satuan_baku | decimal | - | 1000.0 | 3.0 | kosong bila konversi tidak sah |  | dihitung pipeline |
| sumber_faktor_konversi | satuan_standar (g/kg/ml/l) atau konversi_khusus_disetujui | teks | - | satuan_standar | 3.0 | kosong bila tidak ada faktor sah |  | dihitung pipeline |
| satuan_baku | Satuan baku bahan | teks | - | g | 0.0 | - |  | dihitung pipeline |
| harga_per_satuan_baku | harga_per_satuan / faktor_ke_satuan_baku | decimal | Rp per satuan_baku | 53.0 | 7.9 | kosong bila harga atau konversi tidak ada |  | dihitung pipeline |
| flag_outlier_harga | True bila rasio ke median lokal >2,0 atau <0,4 | boolean | boolean | False | 0.0 | - |  | dihitung pipeline |
| rasio_ke_median_lokal | Harga dibagi median deret toko-bahan ±3 minggu (dua sisi; QA retrospektif) | decimal | rasio | 1.0 | 5.0 | kosong bila tidak bisa dihitung |  | dihitung pipeline |
| jendela_outlier | penuh / tepi_awal / tepi_akhir. tepi_akhir = hanya tetangga masa lalu; flag SEMENTARA | teks | - | tepi_awal | 0.0 | - |  | dihitung pipeline |
| flag_outlier_kausal | Flag outlier memakai 6 minggu SEBELUMNYA saja; dipakai untuk fitur model (bebas data masa depan) | boolean | boolean | False | 0.0 | False bila riwayat < 3 titik |  | dihitung pipeline |
| rasio_ke_median_kausal | Harga dibagi median 6 minggu sebelumnya | decimal | rasio | 1.0188679245283019 | 10.7 | kosong bila riwayat < 3 titik |  | dihitung pipeline |
| flag_tanggal_ambigu | True bila tanggal angka bisa dibaca hari-bulan ATAU bulan-hari (hari & bulan <= 12) | boolean | boolean | True | 0.0 | - |  | dihitung pipeline |
| harga_sumber | Teks harga asli | teks | - | Rp 53.000 | 1.2 | - |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| tanggal_sumber | Teks/serial tanggal asli | teks | - | 01/12/2025 | 0.0 | - |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| aturan_tanggal | Aturan parsing tanggal yang dipakai | teks | - | dmy_angka | 0.0 | - |  | dihitung pipeline |
| sumber_data | Asal entri | teks | - | SINTETIS_MENTAH (dataset_sintetis_sultaf_jogja_MENTAH.xlsx) | 0.0 | - |  | dihitung pipeline |
| is_dummy | True = sintetis | boolean | boolean | True | 0.0 | - |  | dihitung pipeline |
| sumber_baris_excel | Nomor baris mentah | integer | - | 2 | 0.0 | - |  | dihitung pipeline |
| sumber_baris_excel_digabung | Baris mentah yang digabung karena duplikat identik | teks | - | 132,133 | 99.0 | - |  | dihitung pipeline |

## penawaran_terkini

Grain: 1 baris = 1 pasangan (id_toko, id_bahan): observasi terakhir + harga valid terakhir

| kolom | arti | tipe | satuan | contoh | pct_kosong | aturan_kosong | kunci | sumber |
|---|---|---|---|---|---|---|---|---|
| id_toko | ID toko | teks | - | T01 | 0.0 | tidak boleh kosong | PK1, FK toko | dihitung pipeline |
| id_bahan | ID bahan | teks | - | B001 | 0.0 | tidak boleh kosong | PK2, FK katalog_bahan | dihitung pipeline |
| nama_toko | Nama toko | teks | - | Pasar Beringharjo | 0.0 | - |  | dihitung pipeline |
| nama_bahan | Nama bahan | teks | - | Beras basmati | 0.0 | - |  | dihitung pipeline |
| tanggal_observasi_terakhir | Tanggal penawaran terakhir pasangan ini | teks | tanggal | 2026-11-30 | 0.0 | - |  | dihitung pipeline |
| ketersediaan_observasi_terakhir | Status stok yang dilaporkan di observasi terakhir. SATU-SATUNYA kolom ketersediaan untuk tampilan | teks | - | tersedia | 0.2 | kosong = tidak diketahui |  | dihitung pipeline |
| harga_observasi_terakhir | Harga di observasi terakhir (bisa kosong atau outlier) | decimal | Rp per satuan_harga | 55000.0 | 6.4 | kosong = tidak tercatat |  | dihitung pipeline |
| flag_outlier_observasi_terakhir | Harga observasi terakhir ditandai outlier | boolean | boolean | False | 0.0 | - |  | dihitung pipeline |
| jendela_outlier_observasi_terakhir | Selalu tepi_akhir untuk minggu terakhir: flag sementara | teks | - | tepi_akhir | 0.0 | - |  | dihitung pipeline |
| status_harga | TERBARU_VALID / FALLBACK_HISTORIS_OUTLIER / FALLBACK_HISTORIS_HARGA_KOSONG / TIDAK_ADA_HARGA_VALID | teks | - | TERBARU_VALID | 0.0 | - |  | dihitung pipeline |
| is_fallback_historis | True bila harga diambil dari observasi lebih lama. BUKAN harga terkini terverifikasi | boolean | boolean | False | 0.0 | - |  | dihitung pipeline |
| tanggal_harga | Tanggal observasi asal harga yang ditampilkan | teks | tanggal | 2026-11-30 | 0.0 | kosong bila tidak ada harga valid |  | dihitung pipeline |
| umur_harga_hari | tanggal_observasi_terakhir - tanggal_harga | integer | hari | 0 | 0.0 | kosong bila tidak ada harga valid |  | dihitung pipeline |
| harga_per_satuan | Harga PENAWARAN valid terakhir per satuan_harga (bukan pengeluaran) | decimal | Rp per satuan_harga | 55000.0 | 0.0 | kosong bila tidak ada |  | dihitung pipeline |
| satuan_harga | Satuan harga penawaran | teks | - | kg | 0.0 | - |  | dihitung pipeline |
| faktor_ke_satuan_baku | 1 satuan_harga = faktor x satuan_baku | decimal | - | 1000.0 | 3.0 | kosong bila konversi tidak sah |  | dihitung pipeline |
| harga_per_satuan_baku | Harga valid terakhir per satuan baku | decimal | Rp per satuan_baku | 55.0 | 3.0 | kosong bila harga/konversi tidak ada |  | dihitung pipeline |
| satuan_baku | Satuan baku bahan | teks | - | g | 0.0 | - |  | dihitung pipeline |
| ketersediaan_saat_harga | Status stok pada tanggal_harga (bukan status hari ini) | teks | - | tersedia | 0.2 | - |  | dihitung pipeline |
| catatan_harga | Penjelasan untuk tampilan bila fallback / tanpa harga | teks | - | Harga dari observasi lebih lama karena harga di observasi te | 92.9 | kosong bila TERBARU_VALID |  | dihitung pipeline |
| sumber_baris_excel_observasi | Baris mentah observasi terakhir | integer | - | 54 | 0.0 | - |  | dihitung pipeline |
| sumber_baris_excel_harga | Baris mentah asal harga | integer | - | 54 | 0.0 | kosong bila tidak ada harga valid |  | dihitung pipeline |
| sumber_data | Asal entri | teks | - | SINTETIS_MENTAH (dataset_sintetis_sultaf_jogja_MENTAH.xlsx) | 0.0 | - |  | dihitung pipeline |
| is_dummy | True = sintetis | boolean | boolean | True | 0.0 | - |  | dihitung pipeline |

## kasus_uji_draft

Grain: 1 baris = 1 kandidat jawaban (resep/bahan) untuk 1 case_id. 45 case_id, 304 baris. KUNCI EVALUASI: tidak dibersihkan

| kolom | arti | tipe | satuan | contoh | pct_kosong | aturan_kosong | kunci | sumber |
|---|---|---|---|---|---|---|---|---|
| sumber_baris_excel | Nomor baris mentah | integer | - | 2 | 0.0 | - | PK | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| case_id | ID kasus uji (bukan unik per baris) | teks | - | TC001 | 0.0 | - |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| pesan_koki | Pesan masukan koki | teks | - | besok masak nasi kebuli kambing 50 porsi, belanja apa aja | 0.0 | - |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| expected_recipe_id | Resep yang diharapkan dikenali | teks | - | R001 | 7.9 | kosong bila bukan berbasis resep | FK resep_standar | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| expected_id_bahan | Bahan yang diharapkan | teks | - | B001 | 3.6 | kosong untuk status *_TIDAK_ADA / AMBIGU_MENU | FK katalog_bahan | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| expected_jumlah | Jumlah yang diharapkan (satuan baku) | teks | satuan baku | 5000 | 4.3 | kosong bila jumlah tidak jelas |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| expected_satuan | Satuan expected_jumlah | teks | - | g | 3.6 | - |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| expected_status | OK / AMBIGU_* / JUMLAH_TIDAK_JELAS / *_TIDAK_ADA / TIDAK_ADA_SUPPLIER | teks | - | OK | 0.0 | - |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| is_synthetic | Selalu True | boolean | boolean | True | 0.0 | - |  | dihitung pipeline |

## intent_berlabel

Grain: 1 baris = 1 kalimat berlabel (untuk Gen AI, BUKAN data transaksi)

| kolom | arti | tipe | satuan | contoh | pct_kosong | aturan_kosong | kunci | sumber |
|---|---|---|---|---|---|---|---|---|
| text | Kalimat koki/staf | teks | - | tolong buatin daftar belanja buat teh adeni 15 porsi | 0.0 | tidak boleh kosong | PK | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| label | Salah satu dari 7 intent (snake_case) | teks | - | buat_draft_belanja | 0.0 | tidak boleh kosong |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| source | Asal kalimat (template_v1) | teks | - | template_v1 | 0.0 | - |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| is_synthetic | True = kalimat sintetis | boolean | boolean | True | 0.0 | kosong -> True |  | dataset_sintetis_sultaf_jogja_MENTAH.xlsx |
| sumber_baris_excel | Nomor baris mentah | integer | - | 2 | 0.0 | - |  | dihitung pipeline |
| sumber_baris_excel_digabung | Baris mentah yang digabung | teks | - | 59,60 | 97.1 | - |  | dihitung pipeline |

## histori_belanja_simulasi

Grain: 1 baris = 1 item permintaan belanja (satu toko per item). SELURUHNYA SIMULASI

| kolom | arti | tipe | satuan | contoh | pct_kosong | aturan_kosong | kunci | sumber |
|---|---|---|---|---|---|---|---|---|
| request_id | ID permintaan koki | teks | - | REQ-20251201-001 | 0.0 | tidak boleh kosong | FK | simulate.py (SIMULASI, seed 20261204) |
| request_item_id | ID item permintaan | teks | - | REQ-20251201-001-01 | 0.0 | tidak boleh kosong | PK | simulate.py (SIMULASI, seed 20261204) |
| id_bahan | ID bahan | teks | - | B001 | 0.0 | - | FK katalog_bahan | simulate.py (SIMULASI, seed 20261204) |
| nama_bahan | Nama bahan | teks | - | Beras basmati | 0.0 | - |  | simulate.py (SIMULASI, seed 20261204) |
| kategori | Kategori bahan | teks | - | bahan_pokok_impor | 0.0 | - |  | simulate.py (SIMULASI, seed 20261204) |
| waktu_permintaan | Waktu koki mengajukan | datetime | datetime WIB | 2025-12-01 08:29:00 | 0.0 | - |  | simulate.py (SIMULASI, seed 20261204) |
| kuantitas_diminta | Kuantitas yang diminta | decimal | satuan_baku | 5500.0 | 0.0 | - |  | simulate.py (SIMULASI, seed 20261204) |
| satuan_baku | Satuan kuantitas & harga | teks | - | g | 0.0 | - |  | simulate.py (SIMULASI, seed 20261204) |
| urgensi | normal / urgent | teks | - | normal | 0.0 | - |  | simulate.py (SIMULASI, seed 20261204) |
| kuantitas_dibeli | Kuantitas terbeli dalam skenario; 0 = gagal (diketahui), kosong = PENDING | decimal | satuan_baku | 5500.0 | 0.4 | kosong = belum dibelanjakan |  | simulate.py (SIMULASI, seed 20261204) |
| harga_aktual_per_satuan | Harga realisasi DALAM SKENARIO per satuan baku | decimal | Rp per satuan_baku | 121.09 | 13.8 | kosong = tidak diketahui (lihat catatan_harga) |  | simulate.py (SIMULASI, seed 20261204) |
| total_biaya_aktual | kuantitas_dibeli x harga_aktual_per_satuan | decimal | Rp | 387488.0 | 13.8 | kosong bila harga tidak diketahui |  | simulate.py (SIMULASI, seed 20261204) |
| harga_penawaran_acuan_per_satuan | Harga penawaran toko minggu itu (pembanding, BUKAN pengeluaran) | decimal | Rp per satuan_baku | 67.0 | 7.6 | - |  | simulate.py (SIMULASI, seed 20261204) |
| id_toko_aktual | Toko tempat membeli | teks | - | T12 | 5.1 | kosong bila gagal/pending | FK toko | simulate.py (SIMULASI, seed 20261204) |
| id_toko_dicoba | Toko yang didatangi (termasuk saat gagal) | teks | - | T12 | 0.5 | - | FK toko | simulate.py (SIMULASI, seed 20261204) |
| status | TERBELI_PENUH / TERBELI_SEBAGIAN / GAGAL / PENDING | teks | - | TERBELI_PENUH | 0.0 | tidak boleh kosong |  | simulate.py (SIMULASI, seed 20261204) |
| alasan_ketidakpenuhan | stok_toko_terbatas, stok_habis_di_toko, tidak_ada_toko_tersedia, spesifikasi_tidak_sesuai | teks | - | stok_toko_terbatas | 87.8 | kosong bila penuh/pending |  | simulate.py (SIMULASI, seed 20261204) |
| catatan_harga | tercatat / harga_belum_dicatat / konversi_satuan_tidak_sah / harga_penawaran_kosong | teks | - | harga_belum_dicatat | 5.1 | kosong bila tidak terbeli |  | simulate.py (SIMULASI, seed 20261204) |
| waktu_pembelian | Waktu pembelian dalam skenario | datetime | datetime WIB | 2025-12-01 12:13:00 | 5.1 | kosong bila gagal/pending |  | simulate.py (SIMULASI, seed 20261204) |
| minggu_penawaran_acuan | Minggu penawaran yang dipakai skenario | teks | tanggal | 2025-12-01 | 0.0 | - |  | simulate.py (SIMULASI, seed 20261204) |
| sumber_data | Label sumber simulasi | teks | - | SIMULASI_v1 (seed 20261204) - data demo, bukan transaksi Sul | 0.0 | - |  | simulate.py (SIMULASI, seed 20261204) |
| is_simulasi | Selalu True | boolean | boolean | True | 0.0 | - |  | simulate.py (SIMULASI, seed 20261204) |

## ledger_item_belanja

Grain: 1 baris = 1 VERSI isi satu request_item_id. Paling banyak satu versi aktif per request_item_id; KPI hanya membaca versi aktif. Isi berubah -> baris baru aktif, baris lama dinonaktifkan (tidak dihapus). Isi sama atau file sama -> tidak ada baris baru. Contoh di sini dari fixture uji

| kolom | arti | tipe | satuan | contoh | pct_kosong | aturan_kosong | kunci | sumber |
|---|---|---|---|---|---|---|---|---|
| request_id | ID permintaan | teks | - | REQ-E2E-001 | 0.0 | tidak boleh kosong |  | CSV item belanja yang diunggah |
| request_item_id | ID item permintaan; kunci pembaruan | teks | - | REQ-E2E-001-01 | 0.0 | tidak boleh kosong | PK1 | CSV item belanja yang diunggah |
| id_bahan | ID bahan (nama kontrak: kode_bahan) | teks | - | B001 | 0.0 | tidak boleh kosong | FK katalog_bahan | CSV item belanja yang diunggah |
| satuan_baku | Satuan kuantitas & harga; harus sama dengan katalog (nama kontrak: satuan) | teks | - | g | 0.0 | tidak boleh kosong |  | CSV item belanja yang diunggah |
| waktu_permintaan | Waktu koki mengajukan; basis filter tanggal | teks | datetime WIB | 2026-12-01 07:00 | 0.0 | tidak boleh kosong |  | CSV item belanja yang diunggah |
| kuantitas_diminta | Kuantitas yang diminta, harus > 0 | decimal | satuan_baku | 5000.0 | 0.0 | tidak boleh kosong |  | CSV item belanja yang diunggah |
| status | TERBELI_PENUH / TERBELI_SEBAGIAN / GAGAL / PENDING (nama kontrak: status_item) | teks | - | TERBELI_PENUH | 0.0 | tidak boleh kosong |  | CSV item belanja yang diunggah |
| kuantitas_dibeli | Kuantitas terbeli; 0 = gagal | decimal | satuan_baku | 5000.0 | 16.7 | kosong = PENDING |  | CSV item belanja yang diunggah |
| harga_aktual_per_satuan | Harga beli realisasi per satuan baku; 0 ditolak (nama kontrak: harga_beli_aktual_per_satuan) | decimal | Rp per satuan_baku | 55.0 | 50.0 | kosong = tidak diketahui, bukan 0 |  | CSV item belanja yang diunggah |
| total_biaya_aktual | kuantitas_dibeli x harga (toleransi Rp1) | decimal | Rp | 275000.0 | 50.0 | kosong bila harga tidak diketahui |  | CSV item belanja yang diunggah |
| id_toko_aktual | Toko tempat membeli (nama kontrak: kode_toko_aktual) | teks | - | T01 | 33.3 | boleh kosong | FK toko | CSV item belanja yang diunggah |
| alasan_ketidakpenuhan | Alasan tidak terpenuhi (nama kontrak: alasan_tidak_penuh) | teks | - | stok_toko_terbatas | 66.7 | boleh kosong |  | CSV item belanja yang diunggah |
| waktu_pembelian | Waktu pembelian; belum divalidasi formatnya | teks | datetime WIB | 2026-12-01 10:00 | 33.3 | boleh kosong |  | CSV item belanja yang diunggah |
| batch_id | Nama file + 10 karakter awal sha256 | teks | - | 01_batch_awal@88e39c11a9 | 0.0 | tidak boleh kosong |  | diisi item_import.py saat impor |
| file_sha256 | Sidik jari isi file; file yang sama tidak diimpor dua kali | teks | - | 88e39c11a927415533e01cdc9463ee4fdfc55c700f6cbc1a5f0d799f2658 | 0.0 | tidak boleh kosong | PK2 | diisi item_import.py saat impor |
| diimpor_pada | Waktu impor menurut jam komputer | teks | datetime lokal | 2026-12-08T00:00:00 | 0.0 | tidak boleh kosong |  | diisi item_import.py saat impor |
| sumber_data | Asal batch, diisi pengunggah | teks | - | skenario_e2e (uji) | 0.0 | tidak boleh kosong |  | diisi item_import.py saat impor |
| is_simulasi | True = uji/simulasi, False = data lapangan. Satu ledger tidak boleh campur | boolean | boolean | True | 0.0 | tidak boleh kosong |  | diisi item_import.py saat impor |
| aktif | True = versi yang dipakai KPI | boolean | boolean | True | 0.0 | tidak boleh kosong |  | diisi item_import.py saat impor |
| digantikan_oleh_batch | batch_id yang menggantikan versi ini | teks | - | 02_batch_update@0d4f2ea452 | 83.3 | kosong bila masih aktif |  | diisi item_import.py saat impor |
