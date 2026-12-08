# F24: pengaruh fitur harga penawaran minggu lalu

**DATA SIMULASI.** Dijalankan 8 Des 2026 dengan `scripts/uji_f24.py` (scikit-learn 1.9.1). Split test tidak dibaca. Prediktor default **tidak diubah**; hasil ini belum dibahas dengan Fariz.

## Metode

- Dua Linear Regression: dengan dan tanpa `harga_median_penawaran_minggu_lalu`. Pembanding: rata-rata 4 minggu.
- Tiga jendela validasi 8 minggu, masing-masing 424 baris. Data latih = minggu train sebelum jendela (689, 1.113, 1.537 baris).
- Preprocessing sama dengan eksperimen FR-09 Fariz, di-fit ulang per jendela.

## Median MAE relatif per bahan (makin kecil makin baik)

| Jendela 2026 | Rata-rata 4 minggu | LR + harga | LR tanpa harga |
|---|---:|---:|---:|
| 30 Mar - 18 Mei | **0,776** | 0,939 | 0,987 |
| 25 Mei - 13 Jul | 0,776 | 0,752 | **0,752** |
| 20 Jul - 7 Sep | 0,623 | 0,638 | **0,597** |

Kesembilan angka sama persis (6 desimal) dengan angka audit pembanding: `f24_skor.csv`.

## Selisih MAE per satuan (tanpa harga dikurangi dengan harga)

Selang 95% bootstrap per minggu: `f24_selisih_mae.csv`.

- Gram (376 baris per jendela): tanpa harga lebih baik di ketiga jendela, tetapi hanya **1-3 gram**, sangat kecil dibanding target yang umumnya ribuan gram.
- Ml: tidak bisa dibedakan di dua jendela; di jendela terakhir fitur harga sedikit membantu (0,8 ml).
- Butir dan lembar (8 baris per jendela): tidak bisa dibedakan.

## Kesimpulan

1. Fitur harga **tidak memberi pengaruh yang berarti secara praktis**. Median per bahan berbalik arah antar jendela (membantu di jendela 1, seri di 2, merugikan di 3), sedangkan selisih rata-rata gram sangat kecil.
2. Ini sesuai rancangan simulator: `simulate.py` tidak memakai harga untuk membentuk permintaan.
3. Tidak ada dasar mengganti rata-rata 4 minggu sebagai default. LR menang di sebagian jendela saja.

## Batasan

- Tiga jendela dan angka pembandingnya sudah diketahui sebelum skrip ini ditulis, jadi ini **reproduksi**, bukan uji yang ditetapkan sebelumnya. Rancangan awal (`../rancangan_uji_F24.md`) hanya memakai jendela ketiga.
- Hanya Linear Regression; Decision Tree tidak diuji.
- Banyak perbandingan dengan 8 minggu per jendela; bootstrap kasar.
- Jangan dibaca sebagai hubungan harga dan permintaan di Sultaf.
