# Handoff DS → Fariz: eksperimen FR-09

> **Paket siap kirim:** `handoff/paket_fariz_fr09/` (zip: `python scripts/build_paket_tim.py`). Panduan lengkap ada di `paket_fariz_fr09/README.md`.

**Status: READY FOR HANDOFF.** Handoff belum selesai karena pembagian kerja belum dikoordinasikan dengan Fariz.

DS (Kemal) **tidak** melatih model baru sebelum ada kesepakatan pembagian kerja. Pekerjaan model (LR vs Decision Tree) tetap milik Fariz.

## 1. Target eksperimen

**Mengestimasi kuantitas bahan yang akan *diminta* per minggu, per bahan.**

Ini **bukan** prediksi stok. Perbedaannya:

| | Forecast kuantitas permintaan pembelian (yang bisa sekarang) | Forecast stok aktual / kapan habis (belum bisa) |
|---|---|---|
| Pertanyaan | "Minggu depan koki kira-kira minta berapa gram beras?" | "Kapan stok beras di gudang habis?" |
| Data yang dibutuhkan | histori permintaan per item | stok awal + pemakaian harian + barang masuk + waste |
| Ada di data kita? | ya, tetapi **simulasi** | **tidak**. Workbook tidak punya stok atau pemakaian |
| Catatan | permintaan dipengaruhi kebiasaan belanja, bukan hanya konsumsi | API-test punya tabel `barang_digunakan`; bila diisi rutin, target ini bisa dinilai ulang |

## 2. Dataset

| Item | Nilai |
|---|---|
| File | `data_science/outputs/fr09/fr09_kuantitas_mingguan.csv` (2.809 baris = 53 bahan × 53 minggu) |
| Spesifikasi mesin | `outputs/fr09/fr09_spesifikasi.json` |
| Grain | (id_bahan, minggu Senin) |
| Target | `target_kuantitas_diminta` = Σ `kuantitas_diminta` item simulasi bahan itu pada minggu itu, dalam `satuan_baku`. Minggu tanpa permintaan = 0 (benar-benar tidak ada permintaan di simulasi) |
| Sumber | `data/simulation/histori_belanja_simulasi.csv` (seed 20261204) + harga penawaran sintetis. Label `sumber_data` ada di setiap baris |

## 3. Fitur

**Allowlist:**

| Fitur | Definisi |
|---|---|
| `id_bahan` | kategorikal; perlu di-encode (mis. one-hot) |
| `lag_1`, `lag_2` | target 1 dan 2 minggu sebelumnya |
| `rata2_4_minggu_sebelumnya` | rata-rata target 4 minggu sebelumnya (tidak termasuk minggu target) |
| `harga_median_penawaran_minggu_lalu` | median harga penawaran per satuan baku minggu sebelumnya; outlier dibuang dengan flag **kausal** |
| `bulan` | bulan dari tanggal minggu |
| `is_ramadan` | minggu beririsan dengan periode Ramadan di simulator |

**Kolom yang dikecualikan (jangan pernah dijadikan fitur):**

| Kolom | Alasan |
|---|---|
| `target_kuantitas_diminta` | target |
| `info_n_item_minggu_target` | dihitung dari minggu target itu sendiri, jadi bocor |
| `minggu` | hanya untuk urutan dan split |
| `minggu_lengkap`, `split`, `sumber_data`, `satuan_baku` | administratif. `satuan_baku` dipakai untuk mengelompokkan metrik |

**Pengaman:** `src/sultaf_ds/fr09_loader.py`.

```python
import sys; sys.path.insert(0, "data_science/src")
from sultaf_ds.fr09_loader import muat_split
X_tr, y_tr, info_tr = muat_split("data_science/outputs/fr09/fr09_kuantitas_mingguan.csv", "train")
X_te, y_te, info_te = muat_split("data_science/outputs/fr09/fr09_kuantitas_mingguan.csv", "test")
```

- `X` hanya berisi kolom allowlist.
- Meminta kolom lain menghasilkan `ValueError`.
- Baris minggu tidak lengkap tidak pernah dikembalikan.
- Perilaku ini diuji di `tests/test_validation.py::TestLoaderFR09`.

## 4. Split temporal

| Split | Rentang minggu | Baris |
|---|---|---|
| `train` | 2025-12-01 s.d. 2026-09-07 | 2.173 |
| `test` | 2026-09-14 s.d. 2026-11-23 (20% minggu lengkap terakhir) | 583 |
| `dikecualikan_minggu_tidak_lengkap` | 2026-11-30 (hanya 1 hari data) | 53 |

- **Test hanya untuk evaluasi akhir.** Tuning hyperparameter memakai validasi berbasis waktu di dalam train, misalnya `TimeSeriesSplit` atau 8 minggu terakhir train.
- **Jangan shuffle.**

## 5. Baseline & kandidat

Baseline (`outputs/fr09/baseline_test.csv`) dihitung di test set:

| satuan | baseline | n | MAE | RMSE | rata-rata target |
|---|---|---|---|---|---|
| g | naif minggu lalu | 517 | 1352,8 | 3328,6 | 2023,3 |
| g | rata-rata 4 minggu | 517 | 1092,7 | 2775,5 | 2023,3 |
| ml | naif minggu lalu | 44 | 2237,0 | 3220,6 | 2190,5 |
| ml | rata-rata 4 minggu | 44 | 1802,2 | 2447,5 | 2190,5 |
| butir, lembar | n = 11 masing-masing | | | | terlalu kecil untuk disimpulkan |

Kandidat pembanding sesuai SRS: **Linear Regression** dan **Decision Tree Regressor**. Keduanya dibandingkan dengan baseline di atas, memakai split dan metrik yang sama.

## 6. Metrik

- Pakai **MAE dan RMSE per `satuan_baku`** (kelompokkan dengan `info["satuan_baku"]`).
- Jangan merata-ratakan gram dengan butir. Bila perlu satu angka ringkas, pakai median MAE relatif per bahan (MAE / rata-rata target) dan jelaskan caranya.
- Project Plan menulis "MAE/F1-score", tetapi F1 tidak relevan untuk regresi.

## 7. Pencegahan kebocoran

- Semua fitur dihitung hanya dari minggu < minggu target.
- Audit (`reports/audit_kebocoran_fr09.csv`): 300/300 baris sampel cocok saat dihitung ulang dari data masa lalu.
- Tes `TestKebocoranFR09`: mengubah data masa depan tidak mengubah fitur masa lalu.
- Fitur harga Phase 1 sempat memakai flag outlier dua sisi, yaitu bocor kecil di 3/2.809 nilai. Ini sudah diganti flag kausal.

## 8. Data hilang

- **Fitur lag:** kosong di minggu-minggu awal, karena belum ada riwayat yang cukup.
  - Jumlah kosong di seluruh 2.809 baris: `lag_1` 53, `lag_2` 106, `rata2_4_minggu_sebelumnya` 212.
  - Pilihannya: buang baris itu dari train, atau imputasi **hanya** dengan statistik train. Tulis pilihan yang dipakai.
- **Fitur harga:** `harga_median_penawaran_minggu_lalu` kosong di 160 baris, yaitu saat tidak ada penawaran valid. Jangan diisi 0.
- **Target nol:** 26,8% baris punya target = 0 (minggu tanpa permintaan). Ini nilai sungguhan, bukan data hilang.
- **Bahan tanpa histori:** 8 dari 61 bahan tidak ada di dataset karena tidak pernah diminta di simulasi.

## 9. Batasan (wajib ditulis di laporan model)

1. Data adalah **simulasi**. Model akan mempelajari aturan `simulate.py`, sehingga metrik tidak menggambarkan akurasi di Sultaf.
2. Seri per bahan pendek (≤ 52 minggu), dengan banyak minggu bernilai 0.
3. Butir dan lembar hanya punya 11 baris test.
4. Ramadan di simulator adalah asumsi DS.

## 10. Usulan pembagian kerja (untuk didiskusikan)

| Siapa | Apa |
|---|---|
| Fariz | encoding, training LR & DT, tuning pakai validasi waktu, tabel perbandingan + alasan pemilihan |
| Kemal | menjaga dataset/spesifikasi, menjawab pertanyaan data, review kebocoran, integrasi angka ke dokumen |
