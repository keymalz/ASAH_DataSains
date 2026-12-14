# PROJECT_STATE: Data Science Sultaf (A26-CS130)

Catatan kontinuitas untuk sesi kerja berikutnya. File ini hanya mencatat keadaan; instruksi tim tetap mengikuti README repo dan arahan supervisor.

| | |
|---|---|
| Diperbarui | 2026-12-12 |
| Fase sekarang | Finalisasi DS fase II: integrasi live, Docker, publikasi, PR lintas repo, audit kepatuhan. Pelacak lengkap: `docs/tracker.md` |
| Repo | `sultaf-data-science` lokal, remote `origin` = `https://github.com/keymalz/asah_ds` (**privat**), branch `main`, CI hijau |
| Asal | `git subtree split --prefix=data_science` dari `asah_kece`; riwayat dan atribusi (keymalz, saasina/Fariz) terbawa. Repo lama tidak diubah |
| Tes | 186 tes OK (12 Des 2026, lokal dan CI); Docker: image dibangun, sehat, uji browser terhadap container LULUS |
| PIC | Muhammad Kemal Sabda Majid; eksperimen forecasting awal oleh Muhammad Fariz Syahada |

## Keadaan 12 Des 2026

- Dashboard Streamlit enam halaman (+ halaman Data backend bila `SULTAF_API_URL` diisi); lokal, Docker, dan **live di Streamlit Community Cloud (mode publik, simulasi): https://asahds-tpopynu9jaidu2yvv6x4mb.streamlit.app**.
- Forecasting: baseline rata-rata 4 minggu menang di validasi; **tidak ada model ML terpasang** (`reports/forecast/`).
- Audit data intent untuk Gen AI (`reports/audit_intent.json`). Koreksi: Gen AI sudah menambah 80 kalimat `urgent_stockout` di kode latih mereka. Usulan DS
  (60 kalimat + tantangan beku) divalidasi dan diajukan: PR `oktavianprstyd/Asah_AE#1`, di-merge oleh Oktavian 14 Des tanpa review tertulis.
- Klien backend live + adapter, diuji terhadap backend `asah_api` lokal berisi data uji fiktif (sama dengan SQL mandiri). Menu Analitik: PR `Morxidia/asah_frontend#5`
  (dites; PR #5 dan #6 sudah di-merge 13 Des; belum diverifikasi di web yang di-deploy).
- Matriks Asah: 19 Terpenuhi, 2 Sebagian (SQ-05, SQ-14), 0 Belum; Main Quest 7/7, Side Quest 12/14 (`docs/asah_checklist.md`); SRS: `docs/srs_compliance.md`.
- Dashboard punya tiga mode akses (`SULTAF_MODE`: publik bawaan, lokal, manajemen dengan login backend); siap deploy publik demo simulasi, menunggu login pemilik akun (README 18).

## Hal yang menunggu keputusan manusia

1. Dashboard sudah live publik (simulasi). Full-stack mengisi `VITE_ANALYTICS_URL` dengan URL itu; bila nanti memakai data nyata, ganti ke mode `manajemen` (login) atau jangan publik.
2. Tim Full-stack: PR #5 dan #6 sudah di-merge; isi `VITE_ANALYTICS_URL` di hosting dan redeploy (lalu DS verifikasi di web live); putuskan perluasan skema (urgensi, tautan pembelian, harga null). Uji integrasi terhadap backend yang di-deploy.
3. Oktavian: PR `Asah_AE#1` sudah di-merge; minta konfirmasi tertulis (definisi `urgent_stockout`, K15, apakah dipakai melatih ulang).
5. Sumber angka "11 bahan terencana vs 9 teramati" (DATA-07).
6. Data primer Sultaf.

## Catatan historis (Phase 1 sampai 3, 4-8 Des 2026)

Bagian di bawah dipertahankan sebagai riwayat keputusan. Path `data_science/` di dalamnya kini berarti root repo ini.

## Keputusan yang berlaku

| Keputusan | Status | Implementasi |
|---|---|---|
| Workbook v1 dipakai untuk enrichment kategori bahan & atribut toko, dengan dependensi dan provenance eksplisit | DISETUJUI | `config/enrichment_*.csv`, `config/PROVENANCE.json`, `scripts/build_enrichment_from_v1.py`; runtime tidak membaca v1 |
| Harga valid sebelumnya sebagai fallback historis bila harga terbaru outlier/kosong, **bukan** harga terkini terverifikasi | DISETUJUI | `penawaran_terkini`: `status_harga`, `is_fallback_historis`, `tanggal_harga`, `umur_harga_hari`, `catatan_harga`; ketersediaan hanya dari observasi terakhir |
| Dataset sintetis untuk development/testing/demo | DISETUJUI | Semua output berlabel `jenis_data`, `is_simulasi`, `label_data` |
| Commit ke branch lokal | DISETUJUI | - |
| Kontrak boleh dibagikan sebagai PROPOSED | DISETUJUI (Phase 3) | `handoff/` |
| TC027 asli dipertahankan; usulan TC027-R1 = minta klarifikasi satuan | DISETUJUI (Phase 3) | `data/evaluation/kasus_uji_usulan_revisi.csv` |
| Push branch DS setelah safety check + identitas terverifikasi | DISETUJUI bersyarat | ditahan sampai identitas dikonfirmasi |
| Menebak konversi telur kg→butir atau roti pita pak→lembar | **DITOLAK** | `config/konversi_khusus.csv` kosong; hanya baris `DISETUJUI` + `sumber` yang dipakai; TC027 = TIDAK_BISA_DIVERIFIKASI |
| Merge, force push, deploy, ubah DB produksi, implementasi frontend, ambil alih kerja Fariz/Full-stack | **HOLD / DILARANG** | Tidak dilakukan |

## Arsitektur

```
data/raw/*.xlsx (read-only, sha256 dites)
   └─ cleaning.py ──(lineage + rekonsiliasi, raise bila selisih≠0)──► data/processed/*.csv
         ▲ enrichment.py ◄── config/ (enrichment_*.csv, konversi_khusus.csv, PROVENANCE.json)
   simulate.py (seed 20261204) ──► data/simulation/histori_belanja_simulasi.csv
   kpi.py (validasi_item + definisi) ──► outputs/integration/*.json|csv (amplop kontrak v0.2.0)
   outputs.py ──► outputs/fr09/ (dataset + spesifikasi + baseline) + audit kebocoran
   validation.py, kasus_uji.py ──► reports/validasi_independen_outlier.csv, rekonsiliasi_kasus_uji.csv
   dictionary.py ──► reports/data_dictionary.*
   compare_reference.py ◄── data/reference/v1 (opsional; dilewati dengan pesan bila tidak ada)
```

Entry point: `python run_pipeline.py` (8 langkah). Kontrak data: `contracts/KONTRAK_DATA_ANALITIK.md`, **v0.2.0, PROPOSED**.

## Selesai di Phase 2

1. **Git safety.** Baseline commit `5ff0d80`; `.gitignore` mencakup venv, cache, dan data client.
2. **Reproducibility.**
   - Enrichment dipisah dari cleaning dan punya provenance.
   - Ada flag `--tanpa-enrichment` dan `ConfigError` yang jelas.
   - `requirements-lock.txt` dibuat.
   - Output deterministik: 3 run menghasilkan 25 file identik selain stempel waktu.
3. **Data quality.**
   - Lineage per baris mentah dan rekonsiliasi jumlah (24.541 = 24.282 + 259 + 0).
   - Audit tanggal ambigu.
   - Fallback harga berlabel.
   - Validasi KPI: duplikat, satuan campur, harga 0, status tidak konsisten.
   - Denominator ketersediaan hanya status yang diketahui.
4. **Validasi independen.**
   - Hasil outlier v1 ditandai in-sample.
   - Ada evaluasi pada seri sintetis baru dan uji sensitivitas ambang.
   - Detektor kausal dipakai untuk fitur.
   - FR-09: minggu tidak lengkap dikecualikan, kolom minggu target bukan fitur, ada audit kebocoran.
5. **KPI** diuji terhadap hitung tangan dan kasus tepi (`tests/test_kpi_edge.py`).
6. **Kontrak integrasi** PROPOSED: ditambah contoh JSON dan pemetaan ke API-test, coba-gurat, dan AE.
7. **Dokumen diperbarui:** README, `reports/main_quest_bukti.md`, `reports/draf_laporan_kemajuan_individu.md`, `reports/handoff.md`, `reports/sumber_dan_scope.md`.

## Selesai di Phase 3 (2026-12-04)

1. **Audit pra-push.**
   - Remote `Morxidia/asah_kece` adalah repo private milik Morxidia, dan `keymalz` punya hak push.
   - Rentang push berisi 85+ file, semuanya di `data_science/`.
   - Tidak ada `.env`, kredensial, token, nomor telepon, atau email di riwayat yang akan di-push. File terbesar 5,9 MB; pack sekitar 194 KiB.
   - Workbook berlabel sintetis di sheet README.
2. **Label data diperbaiki.**
   - Header komentar "DATA SINTETIS/DEMO" ditambahkan ke `config/enrichment_*.csv`.
   - Kolom `label_data` ditambahkan ke 6 CSV integrasi dan baseline.
   - Nama orang sungguhan di fixture uji impor diganti menjadi "Toko Arab Langganan (contoh)".
3. **Identitas Git.**
   - Akun yang login di `gh` adalah `keymalz` (id 203032421, dibuat 2025).
   - Commit memakai `keymalz@users.noreply.github.com`. Untuk akun yang dibuat setelah 2017, format noreply-nya `203032421+keymalz@users.noreply.github.com`.
   - User mengonfirmasi email author. Author ketiga commit ditulis ulang sebelum push pertama (tree identik), dan GitHub menautkan commit ke akun `keymalz`. Push hanya branch DS; HEAD lokal = HEAD remote.
4. **Pengaman fitur FR-09:** `src/sultaf_ds/fr09_loader.py`, dengan 2 tes.
5. **TC027-R1 (PROPOSED)**, dengan 1 tes yang juga memastikan TC027 asli tidak berubah.
6. **Paket handoff** di `handoff/` (Full-stack, Fariz, Oktavian), draf pesan tim, dan draf deskripsi PR. Statusnya **READY FOR HANDOFF**, belum COMPLETED.
7. **Deployment live** dicek read-only. Isinya build Vite "tampilan-gurat" yang memakai localStorage tanpa panggilan `/api`, jadi belum terhubung ke backend. Branch basis integrasi = keputusan tim.
8. **Dokumen baru dan yang diperbarui:** `KEMAL_DS_BRIEFING.md`, draf laporan kemajuan modular, dan update `reports/main_quest_bukti.md`.

## Hasil tes terakhir (2026-12-04)

- Phase 3: `unittest discover` → **Ran 71 tests, OK** (`reports/hasil_tes_phase3.txt`). Notebook dijalankan ulang dengan 0 error.

### Phase 2

- `python -m unittest discover -s tests -v` → **Ran 68 tests, OK**. Rinciannya: parsers 15, pipeline 21, kpi_edge 17, validation 14, client_import 1. Log ada di `reports/hasil_tes_phase2.txt`.
- `python run_pipeline.py` → exit 0.
- `notebooks/build_notebook.py` → 39 sel, 0 error.
- `scripts/build_enrichment_from_v1.py --check` → SAMA.

## Belum selesai / tersisa

- Kontrak masih PROPOSED. Perlu keputusan tim:
  - basis skema (disarankan API-test + perubahan aditif);
  - tipe ID untuk AE (UUID vs integer);
  - pemetaan 7 ↔ 4 intent.
- Kunci kasus uji TC009 (pcs vs lembar) dan TC027 (telur kg→butir) perlu keputusan Oktavian/Sultaf.
- Data primer Sultaf belum ada (daftar minimum ada di `reports/handoff.md` bagian 5).
- Model FR-09 (LR vs Decision Tree) milik Fariz; DS hanya menyediakan dataset, baseline, dan spesifikasi.
- Dasbor: lihat "Dashboard lokal (8 Des)" di bawah. F16 belum.

## Batasan yang diketahui

- Semua angka berasal dari data sintetis/simulasi. Target 40% hemat waktu dan 0% sold out tetap berstatus **target**.
- Detektor outlier (ambang 2,0/0,4) tidak menangkap anomali halus ×1,5 atau ×0,5. Varian kausal tidak menilai 3 titik pertama tiap deret.
- Status outlier di `tepi_akhir` bersifat sementara: bisa berubah saat minggu baru masuk.
- Anomali suntikan berasal dari asumsi DS, sehingga belum mewakili kesalahan input nyata.
- Model FR-09 di data ini hanya akan mempelajari aturan simulator.

## Path penting

- `run_pipeline.py`, `src/sultaf_ds/`, `config/`, `scripts/`, `tests/`
- `contracts/KONTRAK_DATA_ANALITIK.md`, `contracts/contoh/`
- `reports/qa_report.md`, `reports/main_quest_bukti.md`, `reports/handoff.md`, `reports/hasil_tes_phase2.txt`
- `outputs/integration/`, `outputs/fr09/`, `data/review/lineage_baris_mentah.csv`

## Setelah Phase 3 (4–8 Des)

- Paket dataset untuk AI Engineer, Fariz, dan Full-stack (`handoff/paket_*`), commit `620bd55`, `b9e6e92`.
- Eksperimen FR-09 masuk ke branch (`1f36684`, akun `saasina`). Review DS: `reports/review_fr09_fariz.md`. Model belum terbukti mengungguli rata-rata 4 minggu.
- Branch baru tim: `feature/supabase-auth`, `feature/login-ui` (Prisma + PostgreSQL). Review: `reports/review_integrasi_skema_2026-12-08.md`. Risiko: data terbelah PostgreSQL/SQLite.
- Draf pesan ke Fariz dan Full-stack ada di kedua file review, **belum dikirim**.
- Seed dan kontrak Full-stack perlu v0.2 setelah skema basis dipastikan.

## Dashboard lokal (8 Des)

**Dasar:** keputusan user "buat di local laptopku dulu". Ini **bukan** persetujuan supervisor untuk Phase 4. Saat dibangun tidak di-push, tidak di-deploy, tidak di-merge (push menyusul, lihat bagian terakhir).

- `dashboard/app.py`, `src/sultaf_ds/dashboard_data.py`, `src/sultaf_ds/item_import.py`, `requirements-dashboard.txt` (streamlit 1.68.0), `.streamlit/config.toml`.
- Skenario e2e + usulan pemetaan Prisma: `contracts/contoh/skenario_e2e/`.
- Perbaikan bug: `kpi.pemenuhan_per_bahan` error bila tidak ada item selesai.
- Tes: `reports/hasil_tes_dashboard.txt`. Uji browser: `scripts/uji_browser_dashboard.py` (butuh `playwright` + Edge, di luar requirements), bukti `reports/bukti_uji_browser/`.
- Kamus data memuat `ledger_item_belanja` (contoh dari fixture uji).
- Tab Keputusan Belanja: `src/sultaf_ds/keputusan.py`.
- F24 sudah dijalankan: `scripts/uji_f24.py`, `reports/f24/`. Default tetap rata-rata 4 minggu; belum dibahas dengan Fariz.
- Contoh keluaran F27 (belum di web): `scripts/buat_estimasi_mingguan.py`.
- Terbuka: F16 (keputusan Full-stack), pembahasan F24 dengan Fariz, F27, keputusan Oktavian.
- Draf final pesan: `reports/draf_pesan_tim_2026-12-08.md` (**belum dikirim**).

## Langkah berikutnya yang disarankan

1. Kirim draf pesan review ke Fariz dan Full-stack (manual).
2. Pastikan basis skema; setelah itu perbarui seed dan kontrak Full-stack ke v0.2.
3. Minta balasan Oktavian soal pemetaan intent, TC009, TC027-R1.
4. Status HANDOFF COMPLETED baru dicatat setelah penerima mengonfirmasi.

Jangan deploy atau memperluas Phase 4 sebelum disetujui supervisor.

## 8 Des (malam): push dan integrasi

- Push branch DS: 8 Des pemilik DS menyatakan supervisor sudah menyetujui dan meminta push. Nama, kanal, dan bukti persetujuan belum dilampirkan. Cakupan hanya push branch DS; merge, deploy, dan perubahan DB tetap tidak.
- F16/F27 belum terintegrasi (jalur belum disepakati). Telusur lokal: `scripts/bukti_f16_f27.py`.

