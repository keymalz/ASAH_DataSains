# DRAF Laporan Kemajuan Individu (untuk direview Kemal sebelum dikirim)

Nama: Muhammad Kemal Sabda Majid · Learning path: Data Science · Tim A26-CS130 (Sultaf Restaurant)
Periode laporan: s.d. 4 Des 2026

> Hanya memuat pekerjaan yang sudah ada buktinya. Hapus atau ubah bagian yang tidak sesuai dengan yang kamu kerjakan.

## Pekerjaan yang sudah dikerjakan

1. **Audit dataset awal.** Mengaudit workbook sintetis (7 sheet, 23.339 baris penawaran mentah): grain, kunci,
   duplikat, nilai kosong, format harga/tanggal/satuan, dan relasi antartabel.
2. **Pipeline cleaning yang bisa dijalankan ulang** (Python/pandas) dari file mentah ke tabel bersih, dengan antrean review
   dan log perubahan. Hasil: 61 bahan, 20 resep, 211 komposisi, 16 toko, 23.108 riwayat penawaran (231 duplikat identik
   digabung, riwayat tanggal berbeda tetap disimpan). 126 baris masuk antrean review, termasuk 104 harga outlier dan
   konversi satuan yang tidak sah (kg telur ke butir) yang sengaja tidak ditebak.
3. **Verifikasi.** Hasil dibandingkan dengan workbook referensi v1: kunci dan harga riwayat penawaran 100% sama;
   beda yang tersisa disengaja dan dijelaskan. 272 dari 273 kasus uji Gen AI cocok dengan komposisi resep bersih.
   24 unit test lulus, termasuk satu transaksi uji yang angkanya sama dengan hitungan manual (Rp350.000, cakupan harga 66,7%).
4. **Kamus data** (FR-12) dibuat otomatis dari data: arti, tipe, satuan, contoh, aturan kosong, kunci, sumber.
5. **Histori belanja simulasi** berseed (181 permintaan, 4.405 item) dengan kasus terbeli penuh, sebagian, gagal,
   pending, dan harga belum dicatat, karena histori transaksi Sultaf belum tersedia. Semua baris berlabel simulasi.
6. **Notebook EDA** yang menjawab tiga pertanyaan bisnis (bahan yang sering tidak terpenuhi, pengeluaran per kelompok/toko,
   bahan yang perlu dicek lebih awal/supplier cadangan) lengkap dengan definisi dan denominator metrik.
7. **Output siap integrasi** (JSON/CSV usulan) untuk dashboard: ringkasan pengeluaran, item belum terpenuhi, bahan prioritas.
   Belum diuji di web.
8. **Dukungan FR-09:** audit kelayakan model (prediksi kapan stok habis belum layak karena tidak ada data stok/pemakaian),
   dataset mingguan dengan split waktu 80/20 dan baseline MAE/RMSE per satuan untuk eksperimen Fariz.
9. **Alur impor data asli Sultaf**: pemetaan ID stabil, batch berversi, impor ulang tanpa duplikasi, diuji dengan contoh perubahan.

## Bukti

Branch lokal `ds/kemal-data-audit`, folder `data_science/` (tautan GitHub ditambahkan setelah push/PR):
`README.md`, `reports/qa_report.md`, `reports/data_dictionary.md`, `notebooks/01_audit_cleaning_eda.ipynb`,
`outputs/integration/`, `reports/main_quest_bukti.md`.

## Kendala

* Data primer Sultaf (catatan belanja, toko langganan, konversi kemasan) belum diterima; semua analisis masih sintetis/simulasi.
* Tiga branch repo memakai skema dan tipe ID berbeda; kontrak data DS dengan Full-stack belum disepakati.
* Scope model berbeda antardokumen (Checklist: Side Quest; SRS: Must; Use Case: forecasting di luar scope).

## Rencana berikutnya

1. Menyepakati format output dan tipe ID dengan Full-stack, lalu mendampingi integrasi ke dashboard (FR-17).
2. Mendukung Fariz menjalankan perbandingan Linear Regression vs Decision Tree vs baseline di dataset FR-09.
3. Meminta data minimum ke Sultaf (daftar di `reports/handoff.md`) dan mengimpornya bila tersedia.
