# Paket Dataset FR-09 untuk Fariz (Machine Learning): v0.1.0

**Dari:** Kemal (Data Science) · **Untuk:** Fariz dan tim A26-CS130 · **Tanggal:** 4 Des 2026

> ⚠️ **SEMUA DATA DI SINI SIMULASI.** Target berasal dari histori belanja simulasi (seed 20261204), dan harga dari penawaran sintetis. Model yang dilatih di sini hanya **meniru aturan simulator**. Metriknya **tidak boleh** dilaporkan sebagai akurasi di dapur Sultaf.
>
> **Status: READY FOR HANDOFF.** Pembagian kerja belum disepakati. DS **tidak** melatih model. Training dan perbandingan Linear Regression vs Decision Tree adalah pekerjaan Fariz.

---

## 1. Apa yang diprediksi

**Kuantitas bahan yang akan *diminta* koki per minggu, per bahan** (satuan baku: g / ml / butir / lembar).

Target ini **bukan** prediksi stok gudang atau kapan stok habis:

| | Forecast permintaan pembelian (bisa sekarang) | Forecast stok aktual (belum bisa) |
|---|---|---|
| Pertanyaan | "Minggu depan koki minta berapa gram beras?" | "Kapan stok beras di gudang habis?" |
| Data yang dibutuhkan | histori permintaan per item | stok awal + pemakaian + barang masuk + waste |
| Ada di data kita? | ya, tetapi **simulasi** | **tidak** |

---

## 2. Isi paket

| File | Isi |
|---|---|
| `01_dataset/fr09_kuantitas_mingguan.csv` | **dataset utama**: 2.809 baris = 53 bahan × 53 minggu (Senin 2025-12-01 s.d. 2026-11-30) |
| `02_spesifikasi/fr09_spesifikasi.json` | spesifikasi mesin: target, allowlist fitur, kolom terlarang, split, aturan pakai |
| `02_spesifikasi/baseline_test.csv` | MAE/RMSE baseline di test set, per satuan |
| `02_spesifikasi/audit_kebocoran_fr09.csv` | 300 baris sampel yang fiturnya dihitung ulang dari data masa lalu (300/300 cocok) |
| `03_konteks/katalog_bahan.csv` | nama, satuan, dan kategori untuk setiap `id_bahan` (untuk interpretasi dan analisis error) |
| `03_konteks/asumsi_simulasi.json` | asumsi simulator, termasuk periode Ramadan |
| `muat_fr09.py` | **loader aman**: hanya mengembalikan fitur allowlist, menolak kolom bocor |
| `cek_baseline.py` | menghitung ulang baseline. Hasilnya harus sama dengan `baseline_test.csv` (sudah dicek: identik) |
| `MANIFEST.json` | daftar file, jumlah baris, dan sha256 |

Yang dibutuhkan hanya Python + pandas (+ scikit-learn untuk modelmu). Paket ini tidak bergantung pada repo DS.

---

## 3. Mulai cepat

```python
from muat_fr09 import muat_split

PATH = "01_dataset/fr09_kuantitas_mingguan.csv"
X_tr, y_tr, info_tr = muat_split(PATH, "train")   # 2.173 baris
X_te, y_te, info_te = muat_split(PATH, "test")    #   583 baris -> HANYA untuk evaluasi akhir

# X berisi 7 fitur allowlist; info = id_bahan, minggu, satuan_baku (untuk grouping metrik, bukan fitur)
```

```bash
python cek_baseline.py     # cek bahwa angka baseline tereproduksi
```

---

## 4. Kolom dataset

| Kolom | Peran | Arti |
|---|---|---|
| `target_kuantitas_diminta` | **TARGET** | Σ kuantitas diminta bahan itu pada minggu itu (satuan baku). 0 = memang tidak ada permintaan |
| `id_bahan` | fitur | kategorikal. Encode di train saja (misalnya one-hot) |
| `lag_1`, `lag_2` | fitur | target 1 dan 2 minggu sebelumnya |
| `rata2_4_minggu_sebelumnya` | fitur | rata-rata target 4 minggu sebelumnya (tanpa minggu target) |
| `harga_median_penawaran_minggu_lalu` | fitur | median harga penawaran per satuan baku minggu lalu, dengan outlier dibuang memakai flag **kausal** |
| `bulan` | fitur | 1–12 |
| `is_ramadan` | fitur | 1 bila minggu itu beririsan dengan Ramadan di simulator |
| `info_n_item_minggu_target` | **TERLARANG** | dihitung dari minggu target itu sendiri, jadi bocor |
| `minggu` | info | tanggal Senin. Untuk urutan dan split, **bukan** fitur |
| `satuan_baku` | info | kunci untuk menghitung metrik per satuan |
| `minggu_lengkap`, `split`, `sumber_data`, `label_data` | administratif | bukan fitur |

`muat_fr09.py` menolak (`ValueError`) setiap kolom di luar allowlist, termasuk target dan `info_n_item_minggu_target`.

---

## 5. Split waktu (sudah ditentukan, jangan di-shuffle)

| Split | Minggu | Baris |
|---|---|---|
| `train` | 2025-12-01 s.d. 2026-09-07 | 2.173 |
| `test` | 2026-09-14 s.d. 2026-11-23 (20% minggu lengkap terakhir) | 583 |
| `dikecualikan_minggu_tidak_lengkap` | 2026-11-30 (hanya 1 hari data) | 53 |

- **Test hanya dipakai sekali**, untuk evaluasi akhir.
- Tuning hyperparameter memakai validasi waktu **di dalam train**, misalnya `TimeSeriesSplit` atau 8 minggu terakhir train sebagai validasi.
- Encoder, scaler, dan imputer di-fit pada train saja.
- Lag di baris test memakai target asli minggu sebelumnya. Artinya ini skenario prediksi 1 minggu ke depan.

---

## 6. Data kosong dan nol

| Kolom | Kosong | Sebab | Saran |
|---|---|---|---|
| `lag_1` | 53 | minggu pertama tiap bahan | buang baris, atau imputasi dengan statistik **train**, lalu tulis pilihannya |
| `lag_2` | 106 | 2 minggu pertama | idem |
| `rata2_4_minggu_sebelumnya` | 212 | 4 minggu pertama | idem |
| `harga_median_penawaran_minggu_lalu` | 160 | tidak ada penawaran valid minggu lalu | **jangan diisi 0**. Imputasi dari train, atau tambah flag "harga tidak diketahui" |

- **26,8% baris bertarget 0.** Ini nilai sungguhan (minggu tanpa permintaan), bukan data hilang.
- **8 dari 61 bahan tidak ada** di dataset karena tidak pernah diminta di simulasi.

---

## 7. Baseline yang harus dikalahkan (test set)

| Satuan | Baseline | n | MAE | RMSE | Rata-rata target |
|---|---|---|---|---|---|
| g | naif (minggu lalu) | 517 | 1.352,8 | 3.328,6 | 2.023,3 |
| g | rata-rata 4 minggu | 517 | **1.092,7** | **2.775,5** | 2.023,3 |
| ml | naif (minggu lalu) | 44 | 2.237,0 | 3.220,6 | 2.190,5 |
| ml | rata-rata 4 minggu | 44 | **1.802,2** | **2.447,5** | 2.190,5 |
| butir | naif / rata-rata 4 | 11 | 14,8 / 17,3 | 20,2 / 20,4 | 18,5 |
| lembar | naif / rata-rata 4 | 11 | 24,1 / 17,5 | 30,9 / 23,4 | 24,5 |

Butir dan lembar hanya punya 11 baris test, jadi **terlalu sedikit untuk disimpulkan**.

**Metrik:**
- **MAE dan RMSE per `satuan_baku`.** Jangan merata-ratakan gram dengan butir.
- Bila perlu satu angka ringkas, pakai median MAE relatif per bahan (MAE / rata-rata target) dan jelaskan caranya.
- F1-score (disebut di Project Plan) tidak relevan, karena ini regresi.

---

## 8. Usulan langkah eksperimen (keputusan tetap di Fariz)

1. Muat dengan `muat_fr09.py`, tentukan perlakuan nilai kosong, dan encode `id_bahan` (fit di train).
2. Latih **Linear Regression** dan **Decision Tree Regressor** (kandidat sesuai SRS).
3. Tuning dengan validasi waktu di dalam train.
4. Evaluasi sekali di test, per satuan, lalu bandingkan dengan baseline di bagian 7.
5. Tulis tabel perbandingan, alasan pemilihan model, dan batasan (bagian 9).

---

## 9. Batasan yang wajib ditulis di laporan model

1. Data adalah **simulasi**, jadi model mempelajari aturan `simulate.py`, bukan perilaku dapur Sultaf.
2. Seri per bahan pendek (≤ 52 minggu) dan banyak bernilai 0.
3. Butir dan lembar hanya punya 11 baris test.
4. Periode Ramadan di simulator adalah asumsi DS.
5. Tidak ada data stok, jadi ini **bukan** forecast stok habis.

---

## 10. Yang perlu dibahas bersama

1. Pembagian kerja. Usulan DS:
   - **Fariz:** encoding, training, tuning, dan tabel perbandingan.
   - **Kemal:** menjaga dataset, menjawab pertanyaan data, review kebocoran, dan memasukkan angka ke dokumen.
2. Perlakuan nilai kosong mana yang dipakai: buang atau imputasi.
3. Satu angka ringkas untuk laporan: dipakai atau cukup per satuan?
4. Apakah butir dan lembar dilaporkan terpisah dengan catatan "n kecil"?

Paket diperbarui (v0.2) bila ada perubahan dataset. Dokumen lengkap: `data_science/handoff/FARIZ_FR09_HANDOFF.md` di branch `ds/kemal-data-audit` (https://github.com/Morxidia/asah_kece/tree/ds/kemal-data-audit/data_science).
