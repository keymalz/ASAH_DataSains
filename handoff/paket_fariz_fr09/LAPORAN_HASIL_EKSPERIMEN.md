# Laporan Eksperimen Machine Learning FR-09

**Paket:** FR-09 – kuantitas permintaan mingguan per bahan  
**Tanggal pengerjaan:** 4 Desember 2026  
**Model:** Linear Regression dan Decision Tree Regressor  
**Status data:** SIMULASI/DEMO — bukan data operasional atau keuangan Sultaf Restaurant

## 1. Tujuan

Eksperimen ini membandingkan Linear Regression dan Decision Tree Regressor untuk memperkirakan **kuantitas bahan yang akan diminta koki pada setiap minggu, untuk setiap bahan**. Target `target_kuantitas_diminta` menggunakan satuan baku masing-masing bahan, yaitu gram (g), mililiter (ml), butir, atau lembar.

Model ini tidak memprediksi jumlah stok gudang maupun waktu sampai stok habis. Dataset berasal dari histori belanja simulasi dan harga penawaran sintetis. Oleh karena itu, hasil pengujian hanya menunjukkan seberapa baik model meniru pola pada simulator.

## 2. Data dan fitur

Dataset memuat 2.809 baris, yaitu 53 bahan selama 53 minggu. Loader `muat_fr09.py` digunakan untuk mengambil data train dan test. Fitur model mengikuti allowlist di `fr09_spesifikasi.json`:

- `id_bahan` (kategorikal, diubah dengan One-Hot Encoding);
- `lag_1`, `lag_2`, dan `rata2_4_minggu_sebelumnya`;
- `harga_median_penawaran_minggu_lalu`;
- `bulan` dan `is_ramadan`.

Kolom target, `info_n_item_minggu_target`, `minggu`, `satuan_baku`, `split`, dan kolom administratif lainnya tidak dimasukkan sebagai fitur. Dengan demikian, kolom yang berpotensi menyebabkan kebocoran target tidak digunakan.

## 3. Metodologi

### 3.1 Pembagian data

Pembagian waktu dari paket dipertahankan tanpa pengacakan:

| Bagian | Periode | Baris awal |
|---|---|---:|
| Train | 1 Desember 2025–7 September 2026 | 2.173 |
| Test | 14 September–23 November 2026 | 583 |
| Dikecualikan | 30 November 2026 (minggu tidak lengkap) | 53 |

Delapan minggu paling akhir dari bagian train, yaitu **20 Juli–7 September 2026**, digunakan sebagai validasi kronologis. Validasi berisi 424 baris. Test set tidak digunakan untuk tuning hyperparameter atau pemilihan fitur; test baru digunakan untuk evaluasi akhir setelah konfigurasi model ditetapkan.

### 3.2 Penanganan data kosong

- Baris yang belum memiliki salah satu dari `lag_1`, `lag_2`, atau `rata2_4_minggu_sebelumnya` dihapus karena belum memiliki riwayat empat minggu yang diperlukan.
- Dari 2.173 baris train, 1.961 baris digunakan setelah penyaringan riwayat; 212 baris awal dikeluarkan.
- Seluruh 583 baris test tetap dapat dievaluasi karena fitur lag-nya tersedia.
- Nilai kosong pada `harga_median_penawaran_minggu_lalu` diisi menggunakan median yang dihitung dari data training pada saat pipeline di-fit. Indikator nilai kosong turut ditambahkan. Harga yang tidak diketahui tidak diubah menjadi nol.
- Target bernilai nol dipertahankan karena merupakan minggu tanpa permintaan pada data simulasi, bukan nilai yang hilang.

### 3.3 Model dan tuning

Kedua model menggunakan preprocessing yang sama: One-Hot Encoding untuk `id_bahan`, serta imputasi median untuk fitur numerik yang kosong. Preprocessor di-fit hanya pada bagian training di setiap tahap.

Linear Regression digunakan sebagai model linear pembanding. Decision Tree Regressor dituning pada validasi delapan minggu dengan kombinasi `max_depth` = 2, 3, 4, 5, 6, 8, atau tanpa batas; `min_samples_leaf` = 1, 2, 5, 10, atau 20; serta `min_samples_split` = 2, 5, atau 10. Pemilihan konfigurasi menggunakan median MAE relatif per bahan, yaitu median dari (MAE bahan ÷ rata-rata target bahan) pada validasi. Metrik ini dipakai sebagai kriteria tuning agar bahan dengan skala satuan/kuantitas besar tidak mendominasi.

Konfigurasi Decision Tree terpilih:

| Parameter | Nilai |
|---|---:|
| `max_depth` | 8 |
| `min_samples_leaf` | 20 |
| `min_samples_split` | 2 |
| `random_state` | 42 |

Prediksi negatif dipotong menjadi nol karena kuantitas permintaan tidak dapat bernilai negatif.

## 4. Hasil validasi

| Model | Median MAE relatif per bahan |
|---|---:|
| Linear Regression | 0,6384 (63,84%) |
| Decision Tree Regressor (konfigurasi terbaik) | 0,6507 (65,07%) |

Pada validasi, Linear Regression memiliki skor median MAE relatif sedikit lebih rendah. Nilai ini hanya digunakan untuk proses pemilihan/tuning pada bagian train, bukan sebagai hasil evaluasi akhir.

## 5. Hasil evaluasi akhir pada test

MAE dan RMSE dilaporkan terpisah per satuan, sesuai spesifikasi dataset. Angka dalam tabel dibulatkan satu desimal.

| Satuan | n | Baseline naif MAE / RMSE | Baseline rata-rata 4 minggu MAE / RMSE | Linear Regression MAE / RMSE | Decision Tree MAE / RMSE |
|---|---:|---:|---:|---:|---:|
| g | 517 | 1.352,8 / 3.328,6 | 1.092,7 / 2.775,5 | 1.096,4 / 2.591,3 | **1.079,3 / 2.671,6** |
| ml | 44 | 2.237,0 / 3.220,6 | **1.802,2 / 2.447,5** | 1.828,0 / 2.442,5 | 1.829,3 / 2.553,7 |
| butir | 11 | **14,8 / 20,2** | 17,3 / 20,4 | 80,8 / 85,5 | 18,7 / 20,2 |
| lembar | 11 | 24,1 / 30,9 | 17,5 / 23,4 | 71,7 / 76,4 | **12,5 / 15,5** |

## 6. Interpretasi

1. **Satuan gram (g):** Decision Tree menghasilkan MAE 1.079,3 dan RMSE 2.671,6. Keduanya lebih rendah daripada baseline rata-rata empat minggu (MAE 1.092,7; RMSE 2.775,5), tetapi peningkatannya relatif kecil. Linear Regression memiliki RMSE lebih rendah (2.591,3), tetapi MAE sedikit lebih tinggi daripada baseline rata-rata empat minggu.
2. **Satuan mililiter (ml):** Kedua model belum mengungguli baseline rata-rata empat minggu pada MAE. Linear Regression menghasilkan RMSE yang hampir sama dengan baseline (2.442,5 dibanding 2.447,5), sedangkan Decision Tree menghasilkan RMSE lebih tinggi (2.553,7). Untuk satuan ini, baseline rata-rata empat minggu masih menjadi pembanding yang lebih baik secara MAE.
3. **Satuan butir:** Linear Regression memiliki error yang jauh lebih besar. Decision Tree mendekati baseline, tetapi MAE-nya masih lebih tinggi daripada baseline naif. Jumlah test hanya 11 baris, sehingga hasilnya belum kuat untuk menyimpulkan kualitas model.
4. **Satuan lembar:** Decision Tree memperoleh MAE dan RMSE yang lebih rendah daripada kedua baseline. Namun, jumlah test hanya 11 baris sehingga temuan ini harus dianggap indikatif, bukan kesimpulan kuat.
5. Tidak ada satu model yang unggul pada semua satuan. Keputusan model sebaiknya mempertimbangkan satuan yang paling penting dalam kebutuhan sistem; jangan menggabungkan nilai error gram, mililiter, butir, dan lembar menjadi satu MAE/RMSE mentah.

## 7. Kesimpulan dan rekomendasi

Pada data simulasi ini, Decision Tree dengan `max_depth=8`, `min_samples_leaf=20`, dan `min_samples_split=2` memberikan hasil terbaik untuk satuan gram di antara model yang diuji, dengan peningkatan kecil dibanding baseline rata-rata empat minggu. Untuk satuan ml, baseline rata-rata empat minggu masih menghasilkan MAE yang lebih rendah. Hasil untuk butir dan lembar belum cukup kuat karena masing-masing hanya memiliki 11 baris test.

Dengan demikian, belum tepat menyatakan bahwa satu model machine learning secara umum menggantikan baseline untuk seluruh bahan. Decision Tree dapat dipertimbangkan sebagai kandidat untuk prediksi bahan bersatuan gram, tetapi hasilnya perlu diuji kembali dengan data operasional. Baseline rata-rata empat minggu masih layak dipertahankan sebagai pembanding, khususnya untuk ml.

## 8. Batasan

- Seluruh data adalah simulasi; metrik tidak menggambarkan akurasi pada dapur atau kegiatan pembelian Sultaf Restaurant.
- Dataset hanya mencakup sekitar satu tahun dan seri waktu per bahan relatif pendek.
- Banyak target bernilai nol; nilai tersebut mencerminkan tidak adanya permintaan pada minggu terkait di simulator.
- Satuan butir dan lembar masing-masing hanya memiliki 11 baris test, sehingga metriknya sangat sensitif terhadap beberapa prediksi.
- Periode Ramadan dalam dataset mengikuti asumsi simulator.
- Dataset tidak menyediakan stok awal, pemakaian aktual, barang masuk, maupun waste. Model tidak dapat digunakan untuk memperkirakan stok aktual atau kapan stok akan habis.

## 9. File keluaran

Folder `hasil_eksperimen/` berisi:

- `hasil_validasi.csv` — perbandingan model pada validasi;
- `tuning_decision_tree.csv` — seluruh konfigurasi Decision Tree yang diuji;
- `metrik_model_test.csv` — MAE dan RMSE model di test per satuan;
- `perbandingan_baseline_dan_model.csv` — baseline dan model pada test;
- `prediksi_test.csv` — nilai aktual dan prediksi test per bahan/minggu;
- `konfigurasi_eksperimen.json` — catatan konfigurasi, pemisahan data, dan perlakuan missing value.

Skrip replikasi: `eksperimen_fr09.py`. Jalankan dari folder paket dengan:

```bash
python eksperimen_fr09.py
```

Pengecekan baseline dapat diulang dengan:

```bash
python cek_baseline.py
```

Dependensi: Python, pandas, NumPy, dan scikit-learn.
