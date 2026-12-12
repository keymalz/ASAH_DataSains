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

**Hasil tes yang dirujuk.** 8 Des: `python -m unittest discover -s tests -v` → Ran 101 tests, OK (`reports/hasil_tes_dashboard.txt`); `python scripts/uji_browser_dashboard.py` → LULUS di Microsoft Edge. 4 Des: notebook 39 sel tanpa error, enrichment sama dengan v1 (`reports/hasil_tes_phase2.txt`).

## A. Main Quest resmi (Checklist Wajib)

| # | Requirement (persis) | Implementasi sekarang | Bukti (file & lokasi) | Hasil uji aktual | Status | Pekerjaan tersisa |
|---|---|---|---|---|---|---|
| F3 | Mengidentifikasi dan menganalisis bersama tim masalah UMKM yang akan diselesaikan dan menjelaskan peran data dalam solusi tersebut. | Masalah diambil dari wawancara 22 Okt (pencatatan manual, keliling pasar, sold out). Peran data dirumuskan dalam 3 bentuk: katalog, direktori supplier + riwayat, catatan hasil belanja. | `notebooks/01_audit_cleaning_eda.ipynb` bagian 1; `reports/sumber_dan_scope.md` | Tidak ada tes otomatis; isi dicek terhadap PDF Use Case | **terpenuhi** (dinilai ulang 12 Des) | Dasar "bersama tim": dokumen tim asli (Interview dan Use Case 22 Okt; Project Plan dengan DS Fariz dan Kemal pada "Analisis Tren & Prediksi Stok" dan tugas minggu 1 "perumusan masalah data"; SRS FR-09/12/16/17). Keterbatasan: Kemal tidak tercantum di daftar hadir wawancara; tidak ada notulen atau persetujuan tertulis atas rumusan DS di README bagian 3. Konfirmasi ke Fariz disiapkan (`handoff/PESAN_TIM_DRAFT.md` bagian 6), **belum dikirim dan tidak dicatat sebagai persetujuan**. |
| F4 | Merumuskan pertanyaan bisnis yang dapat dijawab melalui analisis data. | 3 pertanyaan bisnis beserta definisi metrik dan denominatornya | Notebook bagian 1, 4, 5, 6 | Setiap pertanyaan dijawab oleh sel yang jalan tanpa error | **terpenuhi** | Validasi relevansi ke Sultaf (mentoring) |
| F5 | Melakukan seluruh tahapan pengolahan data (data wrangling). | Gathering (workbook mentah, sha256 dicek), assessing (audit tipe, kunci, duplikat, kosong, format), cleaning (harga, tanggal, satuan, dedupe, outlier), lineage per baris | `run_pipeline.py`; `src/sultaf_ds/cleaning.py`; `reports/qa_report.md`; `reports/rekonsiliasi_baris.csv`; `data/review/lineage_baris_mentah.csv`; `data/review/review_queue.csv` (126 baris) | `selisih` = 0 di 6 sheet: 24.541 baris mentah = 24.282 dipertahankan + 259 duplikat identik + 0 dikeluarkan. Tes `TestPhase2Hardening.test_rekonsiliasi_semua_cocok` dan `test_lineage_satu_status_per_baris_mentah` OK. Workbook mentah tidak berubah (sha256 dites). | **terpenuhi** (data sintetis) | Data primer Sultaf belum ada; alur impor siap (`client_import.py`) |
| F6 | Mengolah dan menganalisis data untuk menjawab pertanyaan bisnis, disertai penjelasan proses dan hasilnya. | Analisis histori belanja simulasi (4.405 item) dengan KPI tervalidasi; tiga analisis keputusan yang mengikuti filter | Notebook bagian 3–6; `src/sultaf_ds/kpi.py`; `src/sultaf_ds/keputusan.py` | `tests/test_kpi_edge.py`, `tests/test_keputusan.py` OK: daging Rp179.142.532 (48,5%, harga 178/199); cabai bubuk 6/22; saffron 4/16 observasi | **terpenuhi** (pada data simulasi) | Jawaban berlaku untuk skenario simulasi, bukan kondisi Sultaf |
| F7 | Menyajikan temuan dan rekomendasi yang mudah dipahami serta relevan dengan solusi tim. | Tab **Keputusan Belanja**: angka → alasan → baris pendukung → usulan tindakan, untuk pengeluaran, pemenuhan, dan pasokan | `dashboard/app.py`; `reports/bukti_uji_browser/11`–`14` | Diuji di Edge dan AppTest, termasuk filter kategori, data kosong, harga hilang, semua PENDING | **terpenuhi** (lokal, data simulasi) | Belum dipresentasikan ke tim/Sultaf, jadi relevansinya belum dikonfirmasi; belum tampil di web |
| F8 | Menyediakan data atau hasil analisis dalam bentuk yang dapat digunakan oleh anggota tim lain, disertai penjelasan cara penggunaannya. | Tabel bersih CSV, output JSON beramplop kontrak, dataset FR-09 + spesifikasi, kamus data, kontrak data PROPOSED + contoh JSON | `data/processed/`; `outputs/integration/`; `outputs/fr09/fr09_spesifikasi.json`; `reports/data_dictionary.md`; `contracts/KONTRAK_DATA_ANALITIK.md`; `contracts/contoh/`; `reports/handoff.md`; README | JSON ditulis dengan `allow_nan=False`; tes relasi kunci 0 putus; kamus data gagal bila ada tabel tanpa spesifikasi | **sebagian** | Paket FR-09 **sudah dipakai** (commit `1f36684`: eksperimen memakai `muat_fr09.py`). Paket Full-stack dan Gen AI belum ada bukti diterima/dipakai. Kontrak masih **PROPOSED** |
| F9 | Memeriksa ketepatan data dan hasil analisis sebelum digunakan dalam solusi akhir. | Pembanding v1, evaluasi outlier independen, audit kebocoran FR-09, rekonsiliasi kasus uji Gen AI, KPI vs hitung tangan, validasi impor, determinisme | `reports/validasi_independen_outlier.csv`; `reports/audit_kebocoran_fr09.csv`; `reports/rekonsiliasi_kasus_uji.csv`; `reports/hasil_tes_dashboard.txt`; `reports/bukti_uji_browser/` | 101/101 tes OK (8 Des). Impor: 5 baris salah ditolak dengan alasan, unggah ulang tidak menggandakan. Outlier independen: anomali ≥2,5x atau ≤1/3 tertangkap 100%, alarm palsu 3/19.872; ×1,5 dan ×0,5 tertangkap 0%. Kasus uji: TC009 tidak cocok, TC027 tidak bisa diverifikasi | **terpenuhi** | Akurasi lapangan tidak bisa diklaim dari data sintetis |

## B. Side Quest resmi (Checklist Opsional): yang tersentuh

| # | Requirement (persis) | Bukti | Status | Tersisa |
|---|---|---|---|---|
| F12 | Mengembangkan dasbor interaktif menggunakan Streamlit atau teknologi visualisasi lain yang sesuai. | `dashboard/app.py`; `tests/test_dashboard_app.py`; uji di Microsoft Edge 8 Des (`scripts/uji_browser_dashboard.py`, bukti `reports/bukti_uji_browser/`) | terpenuhi (lokal, data simulasi) | Belum di-deploy; belum direview supervisor |
| F13 | Menampilkan indikator bisnis dan menyediakan filter yang relevan untuk membantu pengguna memahami kondisi bisnis. | KPI + filter tanggal, kategori, bahan dipakai bersama tab Ringkasan dan Keputusan Belanja. Browser: filter tanggal 02/12 Rp110.000 (`reports/bukti_uji_browser/07`); B001 Rp385.000; kategori+bahan tanpa data menampilkan pesan kosong; filter rempah mengubah angka keputusan (`reports/bukti_uji_browser/08`, `09`, `14`) | terpenuhi (lokal, data simulasi) | Belum dicoba pengguna Sultaf |
| F14 | Menyediakan pembaruan data melalui unggahan file atau koneksi ke sumber data. | Unggah CSV item belanja: validasi, lalu Terapkan. Di Edge: Rp350.000 → Rp460.000 → unggah ulang tetap Rp460.000; batch bermasalah 5 baris ditolak (`reports/bukti_uji_browser/01`–`06`, `10`) | terpenuhi (unggahan file, lokal) | Belum diuji dengan file dari Sultaf. FR-18 di timeline atas nama Fariz |
| F15 | Memprioritaskan penggunaan data primer yang diperoleh langsung dari UMKM. Jika data primer tidak tersedia atau belum mencukupi, boleh menggunakan data dummy atau data publik yang sesuai dengan karakteristik data asli. | Data primer belum diterima, sehingga dipakai data sintetis berlabel (diizinkan teks requirement). Sumber kebutuhan: wawancara 22 Okt. Daftar data minimum yang diminta: `reports/handoff.md` bagian 5. Cara pembuatan dan batasan: `data/simulation/asumsi_simulasi.json`, `reports/sumber_dan_scope.md`. Menurut pemilik DS, Sultaf belum responsif | terpenuhi (jalur dummy yang diizinkan, dinilai ulang 12 Des) | Data primer transaksi tetap belum ada. Bukti upaya meminta data (tanggal, kanal, tangkapan pesan) **tidak ada di repo dan tidak diklaim**. Uraian lengkap: README bagian 2. |
| F16 | Mengintegrasikan dasbor ke aplikasi web bersama tim Full-stack. | Hanya telusur **lokal** (`scripts/bukti_f16_f27.py` → `reports/bukti_f16_f27.json`): item `REQ-E2E-002-01` PENDING → TERBELI_PENUH, KPI Rp350.000 → Rp460.000; unggah ulang tetap; koreksi harga → Rp470.000 dengan satu versi aktif (tidak menggandakan). Skenario CSV dan pemetaan Prisma usulan: `contracts/contoh/skenario_e2e/` | belum terpenuhi | **Belum ada integrasi ke web**; sumbernya fixture CSV, bukan backend. Menunggu Full-stack: branch dan skema acuan, sumber transaksi, relasi `RestockItem` → `PesananItem`, status per item, arti `RestockItem.harga`, cara dashboard ditampilkan |
| F18 | Menyepakati kebutuhan dan format data bersama tim Gen AI. Jika data primer tidak mencukupi, boleh menggunakan data dummy atau data publik. Penggunaan data dummy atau data publik harus diberi label yang jelas, disertai penjelasan sumber atau cara pembuatannya serta keterbatasan penggunaannya. | Label `jenis_data`/`is_simulasi`/`label_data` di semua output; `data/simulation/asumsi_simulasi.json`; pemetaan ke `SupplierOffer` AE di kontrak bagian 5.3 | sebagian | Belum **disepakati** dengan Oktavian (ID UUID, 7 vs 4 intent) |
| F19 | Melakukan pelabelan, transformasi, atau feature engineering sesuai kebutuhan model. | Fitur FR-09 kausal (lag, rata-rata 4 minggu, harga minggu lalu, bulan, Ramadan) + spesifikasi + loader allowlist; dipakai di eksperimen `1f36684` | terpenuhi (data simulasi) | - |
| F20 | Menyusun kamus data (data dictionary) atau penjelasan isi dataset agar mudah digunakan. | `reports/data_dictionary.md`/`.csv`, termasuk `ledger_item_belanja` (20 kolom, grain per versi item, aturan versi aktif); tes `TestKamusLedger` | terpenuhi | - |
| F21 | Menyiapkan pembagian data yang sesuai untuk training dan testing model serta mencegah kebocoran data. | Split waktu (cutoff 2026-09-14; train 2.173, test 583, minggu tidak lengkap 53 dikecualikan); audit kebocoran + 3 tes kebocoran OK | terpenuhi (data simulasi) | - |
| F23 | Mengembangkan model classification, regression, forecasting, dan model lain yang sesuai kebutuhan fitur. | Regresi kuantitas permintaan mingguan: Linear Regression dan Decision Tree, dikerjakan Fariz (`handoff/paket_fariz_fr09/`); DS menyiapkan dataset dan baseline. Direproduksi DS (`reports/review_fr09_fariz.md`) | terpenuhi (data simulasi) | Model belum dipakai sebagai default |
| F24 | Melakukan feature engineering  dan mengevaluasi pengaruhnya terhadap kinerja model. | `reports/f24/README.md`, `scripts/uji_f24.py`: LR dengan vs tanpa fitur harga di 3 jendela validasi; 9 skor tereproduksi persis. Pengaruh praktisnya tidak berarti | terpenuhi (data simulasi) | Hanya satu fitur dan satu jenis model. Belum dibahas dengan Fariz |
| F25 | Menguji model pada data yang tidak digunakan untuk training dengan pembagian data dan metrik evaluasi yang sesuai. | Split waktu; MAE/RMSE per satuan pada test; tuning di 8 minggu terakhir train (`handoff/paket_fariz_fr09/hasil_eksperimen/`) | terpenuhi (data simulasi) | n kecil untuk butir dan lembar |
| F26 | Membandingkan hasil model dan menjelaskan keterbatasannya jika menguji lebih dari satu model. | Laporan Fariz + review DS: di validasi (satu jendela 20 Jul - 7 Sep; README bagian 13 memakai rata-rata 3 jendela) rata-rata 4 minggu 0,623, LR 0,638, DT 0,651 | terpenuhi (data simulasi) | Kalimat kesimpulan laporan Fariz masih memilih dari angka test; usulan perbaikan belum disampaikan |
| F27 | Mengintegrasikan hasil prediksi ke aplikasi web bersama tim Full-stack. | Baru contoh keluaran: `outputs/integration/estimasi_permintaan_mingguan.json` (53 bahan, minggu 2026-11-30, rata-rata 4 minggu, berlabel simulasi). Dicek lokal: B001 19.025 g sama dengan rata-rata 4 minggu data sumber (`reports/bukti_f16_f27.json`) | **belum terpenuhi** | Belum tampil di web mana pun. Perlu jalur integrasi dan padanan ID bahan (`B0xx` ↔ ID Prisma) dari Full-stack |

**Pembaruan 8 Des (F12-F16).** Dashboard dibangun **lokal** atas keputusan pemilik pekerjaan DS ("buat di local laptopku dulu"), bukan persetujuan Phase 4 dari supervisor. Push branch DS disetujui supervisor menurut pemilik DS (8 Des; bukti belum dilampirkan). Hasil tes: `reports/hasil_tes_dashboard.txt`. F27 belum dihitung karena prediksi belum tampil di web.

### Sudah dikerjakan vs masih menunggu keputusan bersama

| Sudah dikerjakan DS (lokal) | Menunggu keputusan |
|---|---|
| Dashboard, impor, Keputusan Belanja | Supervisor: review hasil; deploy belum dibahas |
| Uji pengaruh fitur F24 | Fariz: pembahasan hasil; prediktor default tetap rata-rata 4 minggu |
| Contoh keluaran estimasi mingguan | Full-stack: skema basis, jalur integrasi (F16, F27) |
| Pemetaan data untuk Gen AI | Oktavian: intent, TC009, TC027-R1 (F18) |
| Rumusan masalah dari sisi DS | Tim: kesepakatan tertulis (F3) |
| Daftar data minimum | Sultaf: data primer (F15) |

### Cara demo singkat (±3 menit)

Dari folder `data_science`:

```powershell
.\.venv\Scripts\python -m streamlit run dashboard\app.py
```

1. Sumber **Histori simulasi**: tunjukkan label simulasi, Rp369.397.389, cakupan 90,8%. Buka tab **Keputusan Belanja**: daging Rp179.142.532; pilih Cabai bubuk (6 dari 22); pilih Saffron (4 dari 16).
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
