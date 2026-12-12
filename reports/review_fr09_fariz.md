# Review DS: eksperimen FR-09 (commit `1f36684`)

**Direview:** 8 Des 2026 oleh DS. **Data SIMULASI.** DS tidak melatih model baru dan tidak mengubah file Fariz.

> Commit berasal dari akun `saasina` dengan pesan "add Fariz FR-09 experiment results". Kepemilikan akun perlu dikonfirmasi.

## Ringkasan

**Eksperimennya rapi dan bisa direproduksi, tetapi belum ada bukti bahwa Linear Regression atau Decision Tree lebih baik daripada rata-rata 4 minggu.** Usulan: pakai rata-rata 4 minggu sebagai prediksi default FR-09, dan laporkan model sebagai eksperimen.

## Yang sudah benar

| Pemeriksaan | Hasil |
|---|---|
| Reproduksi (scikit-learn 1.8.0, salinan paket) | Tabel tuning dan prediksi Decision Tree identik. Linear Regression berselisih ≤ 0,002 (noise numerik) |
| Fitur | Hanya allowlist, lewat `muat_fr09.muat_split` |
| Preprocessing | Imputer dan encoder di-fit di train saja |
| Tuning | 8 minggu terakhir train; test hanya dipakai untuk evaluasi akhir (dari pembacaan kode) |
| Data kosong | Harga kosong diimputasi median train + indikator, tidak diisi 0 |
| Pelaporan | Per satuan, n kecil disebut, batasan simulasi ditulis |

## Temuan yang perlu ditanggapi

Angka dari `scripts/review_fr09_fariz.py` (`review_fr09_selisih_mae.csv`, `review_fr09_mae_relatif.csv`).

### 1. Di validasi, baseline sederhana masih menang

Metrik pemilihan yang dipakai Fariz (median MAE relatif per bahan, makin kecil makin baik). Validasi di sini = **satu jendela** (20 Jul - 7 Sep 2026); README bagian 13 memakai rata-rata tiga jendela bergulir (0,725 / 0,777 / 0,760), jadi angkanya berbeda tetapi urutannya sama:

| Prediktor | Validasi | Test |
|---|---|---|
| **Rata-rata 4 minggu** | **0,623** | 0,715 |
| Linear Regression | 0,638 | 0,707 |
| Decision Tree | 0,651 | 0,731 |
| Naif (minggu lalu) | 0,844 | 0,906 |

Laporan belum mencantumkan baseline di validasi. Menurut aturan pemilihannya sendiri, yang terpilih seharusnya baseline.

### 2. Keunggulan Decision Tree pada gram tidak bisa dibedakan dari kebetulan

Selisih MAE terhadap rata-rata 4 minggu, selang 95% dari bootstrap per minggu (5.000 kali, 11 minggu):

| Satuan | n | Decision Tree | Linear Regression |
|---|---|---|---|
| g | 517 | −13,3 (−212 s.d. +172): tidak bisa dibedakan | +3,7 (−170 s.d. +173): tidak bisa dibedakan |
| ml | 44 | +27,1 (−371 s.d. +448): tidak bisa dibedakan | +25,8 (−359 s.d. +427): tidak bisa dibedakan |
| butir | 11 | +1,4 (−5,4 s.d. +8,1): tidak bisa dibedakan | **+63,5: lebih buruk** |
| lembar | 11 | −5,0 (−10,3 s.d. −0,7): lebih baik | **+54,2: lebih buruk** |

Hasil "lebih baik" pada lembar hanya dari 11 baris satu bahan, di antara banyak perbandingan, jadi anggap indikatif saja. Bootstrap dengan 11 minggu juga kasar.

### 3. Kalimat kesimpulan memilih model dari hasil test

Bagian 7 laporan menyebut Decision Tree sebagai kandidat untuk gram berdasarkan angka **test**, padahal di validasi Linear Regression (dan baseline) lebih baik. Memilih dari test membuat angka test tidak lagi netral.

Usulan kalimat: *"Pada data simulasi, kedua model belum mengungguli rata-rata 4 minggu secara meyakinkan. Baseline dipakai sebagai default."*

### 4. Dugaan penyebab Linear Regression buruk pada butir dan lembar (belum diuji)

Satu model dilatih untuk semua satuan sekaligus, padahal skala targetnya jauh berbeda (rata-rata test: ±2.000 g vs ±19 butir). Bila eksperimen dilanjutkan, bisa dicoba **di validasi, bukan test**:
- model terpisah per satuan; atau
- target dibagi rata-rata train per bahan, lalu dikembalikan saat prediksi.

### 5. Kecil

- `scikit-learn==1.8.0` belum tercantum di file requirements mana pun.
- Metrik relatif membagi dengan rata-rata target. Di validasi ada 1 dari 53 bahan dengan rata-rata 0; median membuat dampaknya kecil.

## Draf pesan ke Fariz (belum dikirim)

> Riz, eksperimen FR-09-nya udah aku review. Bisa direproduksi, fitur sama split-nya aman, nggak ada kebocoran. Satu hal: di validasi, rata-rata 4 minggu (0,623) masih lebih bagus dari LR (0,638) dan DT (0,651), dan keunggulan DT di gram selangnya lewat nol. Jadi menurutku kesimpulannya "baseline dipakai dulu, model belum terbukti lebih baik". Detail dan angkanya di `data_science/reports/review_fr09_fariz.md`. Kalau setuju, bagian 7 laporanmu bisa disesuaikan ya.
