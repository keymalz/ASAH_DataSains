# Sultaf Data Science

Repositori Data Science tim **A26-CS130** (Asah 2026, Smart Procurement & Supplier Directory untuk Sultaf Restaurant).
Berisi pipeline data, dashboard Streamlit, evaluasi forecasting, audit data intent untuk Gen AI, dan dokumentasi kepatuhan.

> **Semua angka di repositori ini berasal dari data SINTETIS atau SIMULASI.** Histori transaksi Sultaf belum ada.
> Jangan menyalinnya ke laporan sebagai pengeluaran, harga, atau kondisi bisnis Sultaf.

## Daftar isi

1. [Status](#1-status) · 2. [Label data sintetis](#2-label-data-sintetis) · 3. [Masalah dan peran data](#3-masalah-dan-peran-data) ·
4. [Tim dan kepemilikan](#4-tim-dan-kepemilikan) · 5. [Arsitektur dan hubungan antar repo](#5-arsitektur-dan-hubungan-antar-repo) ·
6. [Struktur repo](#6-struktur-repo) · 7. [Persiapan](#7-persiapan) · 8. [Menjalankan pipeline](#8-menjalankan-pipeline) ·
9. [Menjalankan dashboard](#9-menjalankan-dashboard) · 10. [Halaman dashboard dan insight](#10-halaman-dashboard-dan-insight) ·
11. [Data, kamus, dan definisi metrik](#11-data-kamus-dan-definisi-metrik) · 12. [Pembaruan data (CSV)](#12-pembaruan-data-csv) ·
13. [Forecasting FR-09: perbandingan model](#13-forecasting-fr-09-perbandingan-model) · 14. [Uji fitur FR-19](#14-uji-fitur-fr-19) ·
15. [Data untuk Gen AI](#15-data-untuk-gen-ai) · 16. [Integrasi dengan aplikasi web](#16-integrasi-dengan-aplikasi-web) ·
17. [Tes dan bukti](#17-tes-dan-bukti) · 18. [Docker dan deployment](#18-docker-dan-deployment) ·
19. [Keterbatasan dan yang tidak boleh diklaim](#19-keterbatasan-dan-yang-tidak-boleh-diklaim) ·
20. [Kepatuhan Asah, keamanan, dan kontribusi](#20-kepatuhan-asah-keamanan-dan-kontribusi)

## 1. Status

| Bagian | Status | Bukti |
|---|---|---|
| Pipeline data (8 langkah, deterministik) | Berjalan, dites | `run_pipeline.py`, `tests/` |
| Dashboard Streamlit (6 halaman) | Berjalan **lokal**, dites di Microsoft Edge pada 1440/768/390 px | `reports/bukti_uji_browser/` |
| Forecasting FR-09 (LR vs Decision Tree + 2 baseline) | Dievaluasi; **belum ada model ML yang dipasang** | `reports/forecast/` |
| Audit data intent untuk Gen AI | Selesai (usulan, tidak mengubah model Gen AI) | `reports/audit_intent.json` |
| Adapter data API Full-stack | Siap, dites dengan fixture sintetis | `src/sultaf_ds/api_adapter.py` |
| Tautan "Analitik" di aplikasi web | **Patch disiapkan, belum diterapkan** (repo Full-stack bukan milik DS) | `integrasi/patches/` |
| Deployment publik | **Belum**. Tidak ada URL | bagian 18 |
| Data primer Sultaf | **Belum ada** | bagian 19 |

Matriks 21 kriteria Asah: [`docs/asah_checklist.md`](docs/asah_checklist.md). Kepatuhan SRS: [`docs/srs_compliance.md`](docs/srs_compliance.md).

## 2. Label data sintetis

Aturan NFR-07: data sintetis harus berlabel di dataset, di README, dan di UI.

- **Dataset**: kolom `label_data` / `is_synthetic` pada tabel dan JSON keluaran.
- **README**: bagian ini dan bagian 19.
- **UI**: banner peringatan di setiap halaman dashboard selama sumbernya simulasi (dites oleh `tests/test_dashboard_app.py` dan uji browser).
- Katalog, resep, dan harga penawaran berasal dari workbook sintetis. Histori belanja dibuat simulator berseed 20261204.
- Nama dan alamat toko berasal dari sumber publik; produk, harga, dan stoknya sintetis.

## 3. Masalah dan peran data

Sumber: wawancara Sultaf Restaurant (Zidan Machbub Kunaifi, 22 Okt 2026) dan SRS tim.

Masalah: daftar belanja ditulis tangan atau lewat WhatsApp, supplier dicari acak, spesifikasi dikonfirmasi berulang lewat telepon,
dan nota direkap manual.

Peran data (sisi DS): (a) membersihkan dan menyatukan data katalog, toko, penawaran; (b) mengubah histori belanja menjadi indikator
yang bisa dipakai manajemen; (c) memberi bahan pembanding untuk draf belanja (estimasi permintaan mingguan); (d) menyiapkan data
berlabel untuk model niat (intent) tim Gen AI.

Lima pertanyaan bisnis yang dijawab dashboard (dihitung oleh `src/sultaf_ds/insight.py`, aturan deterministik, bukan model bahasa):

1. Ke mana uang belanja tercatat terkonsentrasi per kategori dan bahan?
2. Bahan apa yang paling sering tidak terpenuhi (sebagian atau gagal)?
3. Apakah permintaan mendesak lebih sering tidak terpenuhi daripada permintaan biasa?
4. Bahan mana yang pasokannya rawan (sedikit toko tersedia atau sering habis/terbatas)?
5. Berapa kisaran kebutuhan mingguan tiap bahan sebagai pembanding draf belanja?

Prakiraan **bukan** kontrol stok otomatis. Use case tim menyebut ML inventory forecasting di luar scope, sedangkan SRS FR-09 mewajibkan
model prediksi; keputusan DS: prakiraan hanya alat bantu keputusan berlabel, hasilnya dicek manusia.

## 4. Tim dan kepemilikan

| Peran | Nama | Bagian |
|---|---|---|
| Data Science | Muhammad Kemal Sabda Majid | Pipeline, dashboard, insight, data untuk Gen AI, integrasi |
| Data Science | Muhammad Fariz Syahada | Eksperimen forecasting FR-09 (riwayat commit dipertahankan) |
| AI Engineer | Oktavian | Layanan Gen AI (repo terpisah, tidak diubah di sini) |
| Full-stack | Gurat dan tim | Aplikasi web + API (repo terpisah, tidak diubah di sini) |

Keputusan mentor: satu repo per learning path. Repo ini adalah repo DS; isinya dibentuk dari folder `data_science/` di repo gabungan lama
dengan `git subtree split`, sehingga riwayat commit dan atribusi penulis asli ikut terbawa.

## 5. Arsitektur dan hubungan antar repo

```text
raw workbook sintetis ──► pipeline (cleaning, 8 langkah) ──► data/processed/*.csv
                                   │                             │
                                   ▼                             ▼
                         simulasi histori belanja ──► kpi.py ──► dashboard Streamlit (6 halaman)
                                   │                  (satu sumber angka)         ▲
                                   ▼                                              │
                       outputs/integration/*.json                       CSV unggahan (pratinjau terisolasi)
                       outputs/fr09/ (dataset mingguan) ──► forecasting.py
```

| Repo | Peran | Hubungan dengan repo ini |
|---|---|---|
| `sultaf-data-science` (ini) | Pipeline, dashboard, evaluasi | Sumber Streamlit tetap di sini |
| `Morxidia/asah_api` + `asah_frontend` (Full-stack) | Aplikasi operasional (Express + Prisma + PostgreSQL, React) | Dashboard operasional **tetap di sana**. Akses ke Streamlit lewat menu "Analitik" (patch disiapkan) |
| `oktavianprstyd/Asah_AE` (Gen AI) | Layanan chatbot dan model niat | DS hanya menyediakan data dan audit; model tidak diubah |

Tidak ada Metabase. Streamlit adalah dashboard analitik; dashboard operasional di aplikasi web berbeda fungsi.

## 6. Struktur repo

| Lokasi | Isi |
|---|---|
| `run_pipeline.py` | Menjalankan 8 langkah dari workbook mentah sampai keluaran integrasi |
| `src/sultaf_ds/` | `parsers`, `cleaning`, `enrichment`, `simulate`, `kpi`, `insight`, `dashboard_data`, `forecasting`, `intent_audit`, `api_adapter`, `outputs`, `client_import` |
| `dashboard/` | `app.py` (navigasi + sidebar), `umum.py`, `halaman/` (6 halaman) |
| `data/` | `raw/` (input, hanya dibaca), `processed/`, `simulation/`, `review/`, `evaluation/`, `reference/` |
| `outputs/` | `integration/` (JSON/CSV kontrak), `fr09/` (dataset prakiraan) |
| `reports/` | QA, kamus data, evaluasi forecasting, uji F24, audit intent, bukti uji browser |
| `contracts/` | Kontrak data analitik v0.2.0 (**PROPOSED**, belum disetujui tim) |
| `integrasi/patches/` | Patch yang belum diterapkan ke repo Full-stack |
| `docs/` | Matriks Asah, SRS, integrasi, kontribusi Project Brief, pelacak, referensi teknis |
| `handoff/` | Paket yang sudah dikirim ke tiap tim (cuplikan waktu, tidak diperbarui) |
| `tests/` | 153 tes |

Detail aturan cleaning, kunci tabel, dan format keluaran: [`docs/referensi_teknis.md`](docs/referensi_teknis.md).

## 7. Persiapan

Butuh Python 3.12 (diuji 3.12.10). Windows PowerShell, dari root repo:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dashboard.txt -c requirements-lock.txt
```

`requirements-lock.txt` memuat versi persis lingkungan uji. `requirements.txt` hanya dependensi langsung (termasuk scikit-learn 1.9.1).
Tidak ada kunci API, token, atau kata sandi yang dibutuhkan; lihat `.env.example`.

## 8. Menjalankan pipeline

```powershell
.\.venv\Scripts\python run_pipeline.py
```

Sekitar 25 detik. Hasilnya deterministik: menjalankan ulang hanya mengubah stempel waktu. File mentah
`data/raw/dataset_sintetis_sultaf_jogja_MENTAH.xlsx` hanya dibaca dan hash-nya dites.

## 9. Menjalankan dashboard

```powershell
.\.venv\Scripts\python -m streamlit run dashboard\app.py
```

Buka http://localhost:8501. Tersedia lewat Docker (bagian 18).

## 10. Halaman dashboard dan insight

Filter di sidebar (tanggal, kategori, bahan, status, urgensi, supplier) berlaku di semua halaman dan bertahan saat pindah halaman.

| Halaman | Isi |
|---|---|
| Ringkasan Belanja | Pengeluaran tercatat, cakupan harga, pemenuhan, tren per bulan, item belum terpenuhi, bahan prioritas |
| Analitik Bahan | Tabel per bahan, konsentrasi per kategori, bahan paling sering tidak terpenuhi, tren harga aktual |
| Analitik Supplier | Pengeluaran per toko, bahan dengan pasokan rawan |
| Prakiraan & Rekomendasi | Estimasi mingguan per bahan, riwayat, bukti pemilihan metode |
| Mutu Data & Metodologi | Hash sumber, rekonsiliasi baris, cakupan bahan, definisi metrik, keterbatasan |
| Perbarui data | Unggah CSV item belanja: validasi, pratinjau terisolasi, terapkan |

Setiap blok insight mengikuti urutan **pertanyaan bisnis, bukti, interpretasi, rekomendasi, keterbatasan**. Bila sampel terlalu kecil
(di bawah 8 item per bahan, 30 item untuk perbandingan), tidak ada rekomendasi yang dikeluarkan.

## 11. Data, kamus, dan definisi metrik

- Kamus data: `reports/data_dictionary.md` / `.csv` (termasuk 20 kolom ledger item belanja).
- Definisi metrik: `src/sultaf_ds/kpi.py` (`DEFINISI`), tampil di halaman Mutu Data.
- **Pengeluaran tercatat** = jumlah `total_biaya_aktual` item yang dibeli dan berharga. Item tanpa harga **tidak dihitung sebagai Rp0**;
  cakupan harga ditampilkan di samping angkanya (simulasi: 3.795 dari 4.180 item terbeli berharga = 90,8%).
- **Harga penawaran acuan** (`harga_penawaran_acuan_per_satuan`) adalah harga yang ditawarkan toko, **bukan** pengeluaran aktual.
  Kuantitas diminta × harga estimasi tidak pernah diberi label pengeluaran.
- Uji manual yang bisa dihitung tangan (Rp350.000, 66,7%, 50,0%, 25,0%): `docs/referensi_teknis.md`.

## 12. Pembaruan data (CSV)

Halaman **Perbarui data** memvalidasi CSV, menampilkan pratinjau yang terisolasi, dan baru menulis ke ledger lokal
(`data/client_batches/`, tidak masuk git) setelah tombol **Terapkan**. Data produksi tidak pernah ditimpa; impor idempoten
(unggah ulang berkas yang sama tidak menggandakan). Di uji browser, validasi dan penerapan memakan sekitar 0,23 detik
(FR-18: target 5 detik). Skenario uji: `contracts/contoh/skenario_e2e/README.md`.

## 13. Forecasting FR-09: perbandingan model

**Target**: kuantitas permintaan belanja per minggu per bahan (satuan baku), bukan stok atau pemakaian (data stok/pemakaian tidak ada).
**Split**: kronologis. Train sampai 2026-09-14, test 20% minggu terakhir (583 baris, tidak dipakai untuk memilih apa pun).
**Pemilihan**: rata-rata median MAE relatif per bahan pada tiga jendela validasi bergulir 8 minggu **di dalam train**.
Tuning Decision Tree (`max_depth 8`, `min_samples_leaf 20`) juga hanya memakai data train.

Validasi (makin kecil makin baik; sumber `reports/forecast/pemilihan_metode.json`):

| Prediktor | Median MAE relatif (rata-rata 3 jendela) |
|---|---:|
| **Baseline: rata-rata 4 minggu** | **0,725** |
| Decision Tree (dituning) | 0,760 |
| Linear Regression (fitur FR-09) | 0,777 |
| Linear Regression tanpa fitur harga | 0,778 |
| Baseline: sama dengan minggu lalu | 0,964 |

Test (MAE / RMSE per satuan; sumber `reports/forecast/metrik_test.csv`):

| Prediktor | gram (517 baris) | ml (44) | butir (11) | lembar (11) |
|---|---:|---:|---:|---:|
| Sama dengan minggu lalu | 1.352,8 / 3.328,6 | 2.237,0 / 3.220,6 | 14,8 / 20,2 | 24,1 / 30,9 |
| Rata-rata 4 minggu | 1.092,7 / 2.775,5 | **1.802,2** / 2.447,5 | 17,3 / 20,4 | 17,5 / 23,4 |
| Linear Regression | 1.096,4 / 2.591,3 | 1.828,0 / 2.442,5 | 80,8 / 85,5 | 71,7 / 76,4 |
| Decision Tree | **1.079,3** / 2.671,6 | 1.829,3 / 2.553,7 | **18,7** / 20,2 | **12,5** / 15,5 |

MAE dan RMSE dilaporkan **per satuan**; tidak dijumlahkan antar gram, ml, dan butir.

**Alasan memilih rata-rata 4 minggu sebagai metode terpasang**: ia menang pada kriteria yang ditetapkan sebelum melihat test
(validasi), dan selisih model ML di test kecil dibanding target. Linear Regression jauh lebih buruk pada satuan hitung (butir, lembar:
MAE 80,8 dan 71,7 dengan rata-rata target 18,5 dan 24,5). Decision Tree terbaik di gram, butir, lembar pada test, tetapi hanya 11
baris di dua satuan itu dan ia kalah di validasi, jadi tidak dipakai untuk memilih. **Tidak ada model ML yang dipasang di aplikasi.**

Batasan: data sintetis dengan permintaan yang dibentuk simulator; selisih antar metode tidak dibuktikan signifikan secara statistik;
8 bahan katalog tidak punya riwayat (status `TIDAK_ADA_RIWAYAT`, tidak diberi estimasi); estimasi memakai selang min–maks 4 minggu terakhir
yang **bukan interval kepercayaan**. Perintah: `python scripts/evaluasi_forecast.py`. Tes: `tests/test_forecasting.py`.

## 14. Uji fitur FR-19

Fitur diuji: harga penawaran minggu lalu pada Linear Regression, dengan dan tanpa fitur itu, di tiga jendela validasi.
Hasil: tidak ada pengaruh praktis (membantu di satu jendela, seri di satu, merugikan di satu; selisih 1–3 gram dari target ribuan gram).
Konsisten dengan simulator yang tidak memakai harga untuk membentuk permintaan. Rincian: `reports/f24/README.md`;
ulang dengan `python scripts/uji_f24.py`.

## 15. Data untuk Gen AI

- Dataset niat: `data/processed/intent_berlabel.csv` (578 kalimat sintetis, 7 label).
- Audit (`python scripts/audit_intent.py`, hasil `reports/audit_intent.json`): 13 kalimat duplikat persis; tidak ada teks berlabel ganda.
  **Pemisahan acak 20% membocorkan 12,2% kalimat uji** (kerangka template sama dengan data latih); pemisahan per kelompok template: 0%.
- Usulan pemisahan: `outputs/integration/usulan_pemisahan_intent.csv` (latih 452, uji 126 ≥ 100; tiap kelas ada di kedua sisi,
  kelas terkecil di uji `di_luar_topik` berisi 9).
- Catatan Gen AI sendiri: kelas `urgent_stockout` masih 0 contoh. DS tidak mengarang contoh untuknya.
- Ini usulan. Model dan arsitektur Gen AI tidak diubah; kesepakatan tertulis dengan Oktavian belum tercatat.

## 16. Integrasi dengan aplikasi web

Ringkasan di sini, rincian di [`docs/integrasi.md`](docs/integrasi.md).

- Backend asli: Express + Prisma + PostgreSQL, ID integer. Pengeluaran aktual hanya dari `barang-masuk` (Restock).
- `src/sultaf_ds/api_adapter.py` memetakan respons `GET /barang`, `/flow/pesanan`, `/flow/barang-masuk` ke tabel DS. Satuan tak dikenal
  ditolak (tidak ditebak); harga `0` dari API dianggap tidak diketahui.
- **Celah skema** yang harus diputuskan tim: urgensi permintaan, tautan pembelian ke item pesanan (tanpa itu pemenuhan tidak bisa
  dihitung), harga kosong vs Rp0, kode bahan yang sama dengan katalog DS.
- Menu "Analitik" hanya untuk peran MANAJEMEN: `integrasi/patches/frontend-menu-analitik.patch` (lolos `tsc`, bisa diterapkan bersih ke
  klon `asah_frontend`). **Belum diterapkan**; perlu PR dari tim Full-stack. Alamat dashboard dibaca dari `VITE_ANALYTICS_URL`.

## 17. Tes dan bukti

```powershell
.\.venv\Scripts\python -m unittest discover -s tests
```

153 tes, sekitar 1 menit, semuanya lolos pada 12 Des 2026 di environment bersih. Mencakup parsing, cleaning, KPI (termasuk kasus tepi),
simulasi, forecasting, insight (termasuk daftar klaim terlarang), adapter API, audit intent, dan seluruh halaman Streamlit (AppTest).

Uji browser (tidak ada di CI karena butuh Edge/Playwright): `python scripts/uji_browser_dashboard.py` menjalankan alur unggah dan menyapu
6 halaman × 3 lebar (1440/768/390 px) tanpa pengecualian Streamlit dan tanpa overflow horizontal. Hasil: `reports/bukti_uji_browser/hasil.json`
(Microsoft Edge 158, **LULUS**, 12 Des 2026), tangkapan layar di `reports/bukti_uji_browser/`. CI (`.github/workflows/ci.yml`) menjalankan pipeline
dan tes tanpa secret.

## 18. Docker dan deployment

```powershell
docker compose up --build
```

Buka http://localhost:8501. Image hanya memuat data simulasi; unggahan di volume `ledger`. Berkas yang disalin Dockerfile diuji
dengan menjalankan keenam halaman dari salinan minimal (`docker build` sendiri belum dijalankan karena Docker Desktop mati saat diuji).

**Deployment publik belum dilakukan dan tidak ada URL.** Pilihan gratis bila disetujui tim: Streamlit Community Cloud dari repo ini.
Syarat sebelum deploy: persetujuan supervisor, data tetap simulasi berlabel, tidak ada secret (aplikasi tidak butuh), dan akses terbatas
bila repo/URL publik (alamat dashboard dikirim hanya lewat menu Analitik untuk manajemen).

## 19. Keterbatasan dan yang tidak boleh diklaim

- Tidak ada data Sultaf: semua angka simulasi. Tidak ada klaim penghematan (mis. 40%), nol *sold out*, atau akurasi lapangan.
- Simulasi memuat 53 bahan, katalog 61; delapan bahan tanpa riwayat tidak diberi estimasi.
- Selisih jumlah bahan terencana vs teramati (arahan tim menyebut 11 vs 9) **tidak bisa diverifikasi dari data di repo ini**; DS tidak mengarang bahan atau angkanya. Butuh klarifikasi sumbernya (lihat `docs/tracker.md`).
- Konversi kg→butir (telur) dan pak→lembar (roti pita) ditolak supervisor dan tidak dilakukan.
- Dashboard belum berjalan di dalam aplikasi web dan belum di-deploy.
- Prakiraan tidak mengendalikan stok atau pembelian; tidak ada integrasi ERP.
- Kontrak data v0.2.0 berstatus PROPOSED.

## 20. Kepatuhan Asah, keamanan, dan kontribusi

- [`docs/asah_checklist.md`](docs/asah_checklist.md): 21 kriteria (7 Main Quest, 14 Side Quest) dengan status dan bukti.
- [`docs/srs_compliance.md`](docs/srs_compliance.md): FR-02/05/09/10/12/14/16/17/18/19 dan NFR-07.
- [`docs/project_brief_kontribusi_ds.md`](docs/project_brief_kontribusi_ds.md): teks kontribusi DS untuk Project Brief.
- [`docs/tracker.md`](docs/tracker.md): pelacak implementasi (tugas, status, bukti).
- Keamanan: jangan unggah nota, kontak pribadi supplier, resep internal, atau harga kontrak. `.gitignore` menahan `.env`, ledger klien, dan
  `secrets.toml`. Tidak ada kredensial di repo ini.
- Kontribusi: cabang fitur dan PR; jangan force push atau merge langsung ke `main`.
