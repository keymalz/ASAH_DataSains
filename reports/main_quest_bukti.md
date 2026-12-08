# Bukti Main Quest Data Science: Checkpoint 2 (per 4 Des 2026, diperbarui 8 Des)

**Sumber requirement.**
- Teks requirement **disalin persis** dari kolom Data Science, sheet "Tech Stack - 3 LP", `[Asah 2026] Checklist Tech Stack (1).xlsx`: sel F3–F9 untuk Main Quest dan F12–F27 untuk Side Quest.
- Kolom E (centang) di checklist bukan bukti. Isinya True untuk F3, F4, F7 dan False untuk sisanya.

**Aturan status.**
- `terpenuhi`: hasilnya bisa ditunjukkan dan diuji sekarang.
- `sebagian`: ada bukti, tetapi ada syarat requirement yang belum dipenuhi.
- `belum terpenuhi`: belum ada bukti.
- Semua bukti memakai data **sintetis/simulasi**.

**Lokasi bukti.** Relatif ke `data_science/` di branch `ds/kemal-data-audit`: https://github.com/Morxidia/asah_kece/tree/ds/kemal-data-audit/data_science (repo private tim).

**Hasil tes yang dirujuk.** Dijalankan pada 2026-12-04, log ada di `reports/hasil_tes_phase2.txt`:

```
python run_pipeline.py                     -> exit 0, 8 langkah, "Selesai" (dijalankan 3x; 25 file output identik selain stempel waktu)
python -m unittest discover -s tests -v    -> Phase 2: Ran 68 tests, OK. Phase 3 (pra-push): lihat reports/hasil_tes_phase3.txt
python notebooks/build_notebook.py         -> 39 sel, 0 error
python scripts/build_enrichment_from_v1.py --check -> kedua CSV enrichment SAMA dengan ekstraksi v1
```

## A. Main Quest resmi (Checklist Wajib)

| # | Requirement (persis) | Implementasi sekarang | Bukti (file & lokasi) | Hasil uji aktual | Status | Pekerjaan tersisa |
|---|---|---|---|---|---|---|
| F3 | Mengidentifikasi dan menganalisis bersama tim masalah UMKM yang akan diselesaikan dan menjelaskan peran data dalam solusi tersebut. | Masalah diambil dari wawancara 22 Okt (pencatatan manual, keliling pasar, sold out). Peran data dirumuskan dalam 3 bentuk: katalog, direktori supplier + riwayat, catatan hasil belanja. | `notebooks/01_audit_cleaning_eda.ipynb` bagian 1; `reports/sumber_dan_scope.md` | Tidak ada tes otomatis; isi dicek terhadap PDF Use Case | **sebagian** | Rumusan masih dari DS. "Bersama tim" belum ada buktinya: draf pesan ke tim (`handoff/PESAN_TIM_DRAFT.md`) **belum dikirim**. Status naik setelah ada notulen/persetujuan tim. |
| F4 | Merumuskan pertanyaan bisnis yang dapat dijawab melalui analisis data. | 3 pertanyaan bisnis beserta definisi metrik dan denominatornya | Notebook bagian 1, 4, 5, 6 | Setiap pertanyaan dijawab oleh sel yang jalan tanpa error | **terpenuhi** | Validasi relevansi ke Sultaf (mentoring) |
| F5 | Melakukan seluruh tahapan pengolahan data (data wrangling). | Gathering (workbook mentah, sha256 dicek), assessing (audit tipe, kunci, duplikat, kosong, format), cleaning (harga, tanggal, satuan, dedupe, outlier), lineage per baris | `run_pipeline.py`; `src/sultaf_ds/cleaning.py`; `reports/qa_report.md`; `reports/rekonsiliasi_baris.csv`; `data/review/lineage_baris_mentah.csv`; `data/review/review_queue.csv` (126 baris) | `selisih` = 0 di 6 sheet: 24.541 baris mentah = 24.282 dipertahankan + 259 duplikat identik + 0 dikeluarkan. Tes `TestPhase2Hardening.test_rekonsiliasi_semua_cocok` dan `test_lineage_satu_status_per_baris_mentah` OK. Workbook mentah tidak berubah (sha256 dites). | **terpenuhi** (data sintetis) | Data primer Sultaf belum ada; alur impor siap (`client_import.py`) |
| F6 | Mengolah dan menganalisis data untuk menjawab pertanyaan bisnis, disertai penjelasan proses dan hasilnya. | Analisis pada histori belanja simulasi berseed (4.405 item) dengan KPI tervalidasi | Notebook bagian 3–6; `src/sultaf_ds/kpi.py` | 17 tes KPI edge case (`tests/test_kpi_edge.py`) cocok dengan hitungan tangan: total Rp190.000, cakupan 75,0%, penuh/sebagian/gagal 60/20/20 | **terpenuhi** (pada data simulasi) | Jawaban berlaku untuk skenario simulasi, bukan kondisi Sultaf |
| F7 | Menyajikan temuan dan rekomendasi yang mudah dipahami serta relevan dengan solusi tim. | Blok "Temuan (simulasi)" + "Keputusan pengguna" untuk tiap pertanyaan; `bahan_prioritas` punya kolom `alasan` dalam teks | Notebook bagian 4–6; `outputs/integration/bahan_prioritas.json` | Notebook jalan, 0 error; angka di teks dicek ulang terhadap output 2026-12-04 | **sebagian** | Belum dipresentasikan ke tim/Sultaf; belum tampil di web. Bahan presentasi siap: `KEMAL_DS_BRIEFING.md` |
| F8 | Menyediakan data atau hasil analisis dalam bentuk yang dapat digunakan oleh anggota tim lain, disertai penjelasan cara penggunaannya. | Tabel bersih CSV, output JSON beramplop kontrak, dataset FR-09 + spesifikasi, kamus data, kontrak data PROPOSED + contoh JSON | `data/processed/`; `outputs/integration/`; `outputs/fr09/fr09_spesifikasi.json`; `reports/data_dictionary.md`; `contracts/KONTRAK_DATA_ANALITIK.md`; `contracts/contoh/`; `reports/handoff.md`; README | JSON ditulis dengan `allow_nan=False`; tes relasi kunci 0 putus; kamus data gagal bila ada tabel tanpa spesifikasi | **sebagian** | Paket FR-09 **sudah dipakai** (commit `1f36684`: eksperimen memakai `muat_fr09.py`). Paket Full-stack dan Gen AI belum ada bukti diterima/dipakai. Kontrak masih **PROPOSED** |
| F9 | Memeriksa ketepatan data dan hasil analisis sebelum digunakan dalam solusi akhir. | (1) Pembanding v1, ditandai in-sample. (2) Evaluasi outlier **independen** pada seri sintetis baru. (3) Audit kebocoran FR-09. (4) Rekonsiliasi 304 kasus uji Gen AI. (5) KPI vs hitung tangan. (6) Determinisme. | `reports/perbandingan_v1.csv`; `reports/validasi_independen_outlier.csv`; `reports/sensitivitas_ambang_outlier.csv`; `reports/audit_kebocoran_fr09.csv`; `reports/rekonsiliasi_kasus_uji.csv`; `reports/hasil_tes_phase2.txt` | 68/68 tes OK. Outlier independen: anomali ≥2,5x atau ≤1/3 tertangkap 100% (dua sisi), alarm palsu 3 dari 19.872 titik bersih (0,02%); ×1,5 dan ×0,5 tertangkap 0% (batas yang dilaporkan). Kasus uji: 272 cocok + 1 tidak cocok (TC009), 7 cocok + 1 tidak bisa diverifikasi (TC027), 23 konsisten. FR-09: 300/300 fitur sampel sama saat dihitung ulang dari data masa lalu. | **terpenuhi** | Akurasi lapangan tidak bisa diklaim dari data sintetis |

## B. Side Quest resmi (Checklist Opsional): yang tersentuh

| # | Requirement (persis) | Bukti | Status | Tersisa |
|---|---|---|---|---|
| F12 | Mengembangkan dasbor interaktif menggunakan Streamlit atau teknologi visualisasi lain yang sesuai. | `dashboard/app.py`; `tests/test_dashboard_app.py`; uji di Microsoft Edge 8 Des (`scripts/uji_browser_dashboard.py`, bukti `reports/bukti_uji_browser/`) | terpenuhi (lokal, data simulasi) | Belum di-deploy; belum direview supervisor |
| F13 | Menampilkan indikator bisnis dan menyediakan filter yang relevan untuk membantu pengguna memahami kondisi bisnis. | KPI pengeluaran, cakupan harga, penuh, gagal; filter tanggal, kategori, bahan. Di browser, filter bahan B001: Rp385.000 (= 7.000 g x Rp55), cakupan 100,0%, penuh 2, gagal 0 (`reports/bukti_uji_browser/07_filter_B001.png`); `tests/test_dashboard.py` | terpenuhi (lokal, data simulasi) | Filter tanggal dan kategori diuji otomatis, belum di browser. Belum dicoba pengguna Sultaf |
| F14 | Menyediakan pembaruan data melalui unggahan file atau koneksi ke sumber data. | Unggah CSV item belanja: validasi, lalu Terapkan. Di browser: Rp350.000, update Rp460.000, unggah ulang tetap Rp460.000 tanpa tombol Terapkan; uji di Microsoft Edge 8 Des (`scripts/uji_browser_dashboard.py`, bukti `reports/bukti_uji_browser/`) | terpenuhi (unggahan file, lokal) | Baris ditolak diuji otomatis, belum di browser. Belum diuji dengan file dari Sultaf. FR-18 di timeline atas nama Fariz |
| F15 | Memprioritaskan penggunaan data primer yang diperoleh langsung dari UMKM. Jika data primer tidak tersedia atau belum mencukupi, boleh menggunakan data dummy atau data publik yang sesuai dengan karakteristik data asli. | Data primer belum diterima; data sintetis dipakai dan diberi label di setiap output | sebagian | Daftar data minimum ke Sultaf (`reports/handoff.md` bagian 4) |
| F16 | Mengintegrasikan dasbor ke aplikasi web bersama tim Full-stack. | Skenario dan usulan pemetaan ke Prisma: `contracts/contoh/skenario_e2e/README.md` | belum terpenuhi | Menunggu keputusan Full-stack; belum ada integrasi |
| F18 | Menyepakati kebutuhan dan format data bersama tim Gen AI. Jika data primer tidak mencukupi, boleh menggunakan data dummy atau data publik. Penggunaan data dummy atau data publik harus diberi label yang jelas, disertai penjelasan sumber atau cara pembuatannya serta keterbatasan penggunaannya. | Label `jenis_data`/`is_simulasi`/`label_data` di semua output; `data/simulation/asumsi_simulasi.json`; pemetaan ke `SupplierOffer` AE di kontrak bagian 5.3 | sebagian | Belum **disepakati** dengan Oktavian (ID UUID, 7 vs 4 intent) |
| F19 | Melakukan pelabelan, transformasi, atau feature engineering sesuai kebutuhan model. | Fitur FR-09 kausal (lag, rata-rata 4 minggu, harga minggu lalu dengan flag outlier kausal, bulan, Ramadan) + spesifikasi; rancangan uji pengaruh satu fitur `reports/rancangan_uji_F24.md` | sebagian | Fitur dipakai di eksperimen FR-09 (`1f36684`); pengaruh fitur **belum diuji** (rancangan menunggu Fariz) |
| F20 | Menyusun kamus data (data dictionary) atau penjelasan isi dataset agar mudah digunakan. | `reports/data_dictionary.md`/`.csv`, termasuk `ledger_item_belanja` (20 kolom, grain per versi item, aturan versi aktif); tes `TestKamusLedger` | terpenuhi | - |
| F21 | Menyiapkan pembagian data yang sesuai untuk training dan testing model serta mencegah kebocoran data. | Split waktu (cutoff 2026-09-14; train 2.173, test 583, minggu tidak lengkap 53 dikecualikan); audit kebocoran + 3 tes kebocoran OK | terpenuhi (data simulasi) | - |
| F23–F27 | Model prediksi (mengembangkan, feature engineering, menguji, membandingkan, mengintegrasikan) | Eksperimen LR vs Decision Tree oleh Fariz (`handoff/paket_fariz_fr09/LAPORAN_HASIL_EKSPERIMEN.md`), direview DS (`reports/review_fr09_fariz.md`); rancangan F24 | sebagian | F24 baru rancangan, belum dijalankan. Model belum terbukti mengungguli rata-rata 4 minggu. F27 belum: prediksi tidak tampil di web |

**Pembaruan 8 Des (F12-F16).** Dashboard dibangun **lokal** atas keputusan pemilik pekerjaan DS ("buat di local laptopku dulu"), bukan persetujuan Phase 4 dari supervisor. Hasil tes: `reports/hasil_tes_dashboard.txt`. F27 belum dihitung karena prediksi belum tampil di web.

### Cara demo singkat (±3 menit)

Dari folder `data_science`:

```powershell
.\.venv\Scripts\python -m streamlit run dashboard\app.py
```

1. Sumber **Histori simulasi**: tunjukkan label simulasi, Rp369.397.389, cakupan 90,8%, lalu persempit tanggal.
2. Tab **Perbarui data**: pilih "Uji / simulasi", isi asal data, unggah `contracts/contoh/skenario_e2e/01_batch_awal.csv`, klik **Terapkan**.
3. Sumber **Unggahan: uji/simulasi**: Rp350.000.
4. Unggah `02_batch_update.csv`, Terapkan: Rp460.000.
5. Unggah `01_batch_awal.csv` lagi: "sudah pernah diimpor", total tetap.
6. Filter bahan **Beras basmati**: Rp385.000.
7. Unggah `03_batch_bermasalah.csv` (tanpa diterapkan): 5 baris ditolak dengan alasan.

Untuk mengulang demo dari awal, hapus `data/client_batches/ledger_item_uji.csv`.

Yang jangan diklaim: data Sultaf, integrasi web, prediksi model di dashboard.

## C. Komitmen tambahan Project Plan / SRS (bukan checklist resmi)

| Komitmen | Sumber | Bukti | Status | Catatan |
|---|---|---|---|---|
| FR-09 prediksi (LR vs Decision Tree, MAE/RMSE, test 20%) | SRS (Must), Project Plan | Dataset + split + baseline + spesifikasi + audit kebocoran | sebagian | "Kapan stok habis" tidak layak (tanpa data stok/pemakaian). `barang_digunakan` di API-test bisa membuka jalan bila diisi. |
| FR-12 kamus data | SRS (Should) | lihat F20 | terpenuhi | - |
| FR-16 dashboard Streamlit | SRS (Should) | lihat F12-F14 | sebagian | Jalan lokal; belum di-deploy. Di timeline dikerjakan bersama Fariz |
| FR-17 label prioritas di dashboard | SRS | `bahan_prioritas.json`; tabel di dashboard Streamlit berlabel "aturan, bukan prediksi model" | sebagian | Belum tampil di web app; belum ada prediksi model |
| Target 40% hemat waktu, 0% sold out | Use Case / SRS | - | **target, bukan hasil** | Tidak bisa diukur dari data sintetis |

## D. Status handoff (Phase 3)

| Penerima | Paket | Status |
|---|---|---|
| Full-stack | `handoff/FULLSTACK_HANDOFF.md` + `contracts/` | READY FOR HANDOFF (belum dikirim/dibahas) |
| Fariz | `handoff/paket_fariz_fr09/` | **DIPAKAI** (commit `1f36684`, akun `saasina`; konfirmasi tertulis Fariz belum dicatat) |
| Oktavian | `handoff/GENAI_OKTAVIAN_HANDOFF.md` + `data/evaluation/kasus_uji_usulan_revisi.csv` | READY FOR HANDOFF (mapping intent masih usulan) |

HANDOFF COMPLETED baru boleh ditulis setelah ada konfirmasi dari penerima, misalnya balasan chat, notulen, atau pemakaian file di branch mereka.
