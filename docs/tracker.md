# Pelacak implementasi: finalisasi Data Science, pemisahan repo, integrasi, dan audit kepatuhan

Diperbarui 12 Des 2026. ID mengikuti urutan arahan eksekusi; judul tugas diringkas.
**Status**: NOT_STARTED, IN_PROGRESS, IMPLEMENTED (dikerjakan, belum cukup bukti), VERIFIED (ada bukti yang bisa diperiksa),
BLOCKED (butuh keputusan/izin pihak lain), NOT_APPLICABLE. VERIFIED hanya diberikan bila ada bukti.
Semua bukti memakai data sintetis/simulasi. Prioritas: P0 wajib untuk pengumpulan, P1 penting, P2 bila sempat.

## Pemisahan repositori (REPO)

| ID | Tugas | P | Status | Bukti / kendala |
|---|---|---|---|---|
| REPO-01 | Repo DS khusus | P0 | VERIFIED | Privat: `keymalz/asah_ds` (dibuat 12 Des 2026, `main` didorong tanpa force push; SHA remote = lokal saat didorong). Pindai riwayat penuh: tanpa token, kunci privat, atau kontak pribadi |
| REPO-02 | Riwayat dan atribusi terjaga | P0 | VERIFIED | `git subtree split`; `git shortlog`: 23 commit keymalz, 1 commit saasina (Fariz), dipertahankan saat push |
| REPO-03 | Tanpa menulis ulang remote bersama, tanpa force push; DS lama tidak dihapus | P0 | VERIFIED | `asah_kece` hanya di-fetch; `ds/kemal-data-audit` dan folder `data_science/` di sana tidak diubah |
| REPO-04 | Struktur repo | P1 | VERIFIED | README bagian 6; path generator disesuaikan (`4125d14`) |
| REPO-05 | Reproduksi dari environment bersih + CI minimal | P0 | VERIFIED | Klon bersih: pipeline 8/8 dan 153 tes lolos (jumlah saat itu). CI GitHub run `48971360135` hijau: job `tes` (186 tes) dan `docker`. Run pertama `48971021374` **gagal** karena selisih numerik 3,4e-5 Linux vs Windows pada skor regresi linear; tes diperbaiki (toleransi hanya untuk regresi linear) |

## Main Quest (MQ) dan pertanyaan bisnis

| ID | Tugas | P | Status | Bukti / kendala |
|---|---|---|---|---|
| MQ-01 | Masalah dan peran data | P0 | IMPLEMENTED | README bagian 3. Kesepakatan tertulis tim belum ada (Sebagian) |
| MQ-02 | Pertanyaan bisnis | P0 | VERIFIED | `insight.py`, `tests/test_insight.py` |
| MQ-03 | Data wrangling | P0 | VERIFIED | `reports/qa_report.md`, lineage, tes parsing |
| MQ-04 | Analisis dan penjelasan | P0 | VERIFIED | halaman Analitik, notebook |
| MQ-05 | Temuan dan rekomendasi | P0 | VERIFIED | blok insight; tes klaim terlarang |
| MQ-06 | Data untuk tim + cara pakai | P0 | VERIFIED | `outputs/integration/`, `contracts/`; konfirmasi penerima belum ada |
| MQ-07 | Verifikasi akurasi | P0 | VERIFIED | `reports/perbandingan_v1.csv`, `tests/test_kpi_edge.py` |

## Data engineering (DATA)

| ID | Tugas | P | Status | Bukti / kendala |
|---|---|---|---|---|
| DATA-01 | Inventaris sumber dan lineage | P0 | VERIFIED | `reports/sumber_dan_scope.md`, `data/review/lineage_baris_mentah.csv`, rekonsiliasi baris tanpa selisih |
| DATA-02 | Cleaning yang dapat diulang | P0 | VERIFIED | `run_pipeline.py` deterministik; tes `test_pipeline` |
| DATA-03 | Kamus data | P0 | VERIFIED | `reports/data_dictionary.md` |
| DATA-04 | Label sintetis di data, README, UI | P0 | VERIFIED | kolom `label_data`; tes banner AppTest + uji browser |
| DATA-05 | Satu sumber KPI | P0 | VERIFIED | `kpi.py`; tes adapter membandingkan dengan `kpi` |
| DATA-06 | Skema ledger dan impor data asli | P1 | VERIFIED | `client_import.py`, `tests/test_client_import.py` |
| DATA-07 | Selisih jumlah bahan terencana (11) vs teramati (9) | P1 | **BLOCKED** | Sumber angka tidak ditemukan di repo. Tidak dikarang; butuh klarifikasi dari tim |

## Business intelligence (BI)

| ID | Tugas | P | Status | Bukti / kendala |
|---|---|---|---|---|
| BI-01 | Estimasi tidak berlabel pengeluaran aktual | P0 | VERIFIED | `kpi.py`: harga penawaran dan harga aktual terpisah; tes terkait |
| BI-02 | Alur pertanyaan → bukti → interpretasi → rekomendasi → keterbatasan | P0 | VERIFIED | `insight.py` |
| BI-03 | Mesin insight deterministik | P0 | VERIFIED | tes determinisme di `test_insight.py` |
| BI-04 | Tanpa klaim 40%, nol *sold out*, penghematan | P0 | VERIFIED | tes daftar klaim terlarang |
| BI-05 | Sampel kecil tidak menghasilkan rekomendasi | P1 | VERIFIED | ambang `MIN_ITEM_BAHAN`, `MIN_ITEM_BANDING`; tes |

## Dashboard (DASH)

| ID | Tugas | P | Status | Bukti / kendala |
|---|---|---|---|---|
| DASH-01 | Lima halaman analitik + Perbarui data | P0 | VERIFIED | `dashboard/halaman/` (6 file), AppTest |
| DASH-02 | Filter konsisten antar halaman | P0 | VERIFIED | `test_dashboard_app.py` (propagasi); uji browser |
| DASH-03 | Unggah CSV terisolasi, tidak menimpa produksi | P0 | VERIFIED | `test_dashboard_app.py`, `hasil.json` |
| DASH-04 | Pembaruan ≤ 5 detik | P1 | VERIFIED | ~0,23 detik di Edge; tes FR-18 |
| DASH-05 | Uji browser 1440/768/390 | P0 | VERIFIED | `reports/bukti_uji_browser/`; 18 kombinasi |
| DASH-06 | Tanpa Metabase, sumber Streamlit di repo DS | P0 | VERIFIED | struktur repo |

## Forecasting (ML)

| ID | Tugas | P | Status | Bukti / kendala |
|---|---|---|---|---|
| ML-01 | Audit kerja forecasting Fariz | P0 | VERIFIED | `reports/review_fr09_fariz.md`; tes mereproduksi metriknya (delta 0,01) |
| ML-02 | Target = kuantitas permintaan belanja | P0 | VERIFIED | `pemilihan_metode.json` |
| ML-03 | Split kronologis | P0 | VERIFIED | `tests/test_forecasting.py` |
| ML-04 | LR vs DT + baseline, MAE/RMSE per satuan | P0 | VERIFIED | `reports/forecast/metrik_test.csv` |
| ML-05 | Evaluasi feature engineering | P1 | VERIFIED | `reports/f24/README.md` |
| ML-06 | Pilih berdasarkan bukti, utamakan baseline bila menang | P0 | VERIFIED | rata-rata 4 minggu terpilih; tes: mengubah target test ×10 tidak mengubah pilihan |
| ML-07 | Kasus tepi dan kontrak keluaran tanpa kepercayaan karangan | P1 | VERIFIED | status `OK/DATA_TIDAK_CUKUP/TIDAK_ADA_RIWAYAT`; selang min–maks dilabel bukan interval kepercayaan |

## Data untuk Gen AI (AI-DATA)

| ID | Tugas | P | Status | Bukti / kendala |
|---|---|---|---|---|
| AI-DATA-01 | Inspeksi repo Gen AI (read-only) | P1 | VERIFIED | `Asah_AE` commit 9df1f67; temuan di `docs/integrasi.md` |
| AI-DATA-02 | Kontrak data dan dataset intent | P1 | IMPLEMENTED | `handoff/GENAI_OKTAVIAN_HANDOFF.md`; kesepakatan Oktavian belum ada. Koreksi: Gen AI sudah menambah 80 kalimat `urgent_stockout` di `tools/train_intent.py` (CSV usulan mereka tetap 0) |
| AI-DATA-03 | Audit duplikat, konsistensi label, kebocoran, ≥ 100 contoh uji | P1 | VERIFIED | `reports/audit_intent.json`; `tests/test_intent_audit.py` (126 contoh uji, kebocoran 0%) |
| AI-DATA-04 | Usulan `urgent_stockout` sintetis + tantangan beku, divalidasi dengan kode latih Gen AI | P1 | VERIFIED (diusulkan) | `outputs/integration/gen_ai/`, `reports/validasi_urgent_stockout.json`, `tests/test_usulan_urgent_stockout.py` (6 tes). Hasil optimistis; di-merge oleh Gen AI tanpa review tertulis |
| AI-DATA-05 | Ajukan usulan ke repo Gen AI | P1 | VERIFIED | PR `oktavianprstyd/Asah_AE#1` (hanya file data baru), **di-merge oleh Oktavian 14 Des 2026** (SHA `1944caf`), tanpa komentar/review. Diterima ke repo Gen AI; belum ada konfirmasi tertulis bahwa dipakai melatih ulang |

## Integrasi (INT)

| ID | Tugas | P | Status | Bukti / kendala |
|---|---|---|---|---|
| INT-01 | Inspeksi backend nyata | P0 | VERIFIED | `docs/integrasi.md` |
| INT-02 | Jalur integrasi paling sederhana yang aman | P1 | VERIFIED | Klien baca-saja `api_client.py` + adapter; diuji terhadap backend `asah_api` 49a68d6 yang dijalankan lokal (`reports/bukti_integrasi_backend/`) |
| INT-03 | Metrik konsisten | P0 | VERIFIED | adapter vs `kpi` (tes); live: DS = SQL mandiri = hitungan tangan = Rp1.270.000 (7 item, 6 berharga) |
| INT-04 | Menu Analitik + kontrol akses | P1 | MERGED | PR `Morxidia/asah_frontend#5` di-merge 13 Des 2026 oleh Full-stack; tsc, build, eslint lolos; dites di browser (KOKI tanpa menu, MANAJEMEN dengan menu). **Belum diverifikasi di web yang di-deploy** (`VITE_ANALYTICS_URL` di hosting). Dashboard Streamlit publik (simulasi) |
| INT-05 | Integrasi prediksi | P1 | MERGED | Tab Prakiraan Belanja (MANAJEMEN) di PR `Morxidia/asah_frontend#6`, di-merge 13 Des 2026: tsc, build, eslint lolos; browser per peran lolos. Estimasi kebutuhan belanja, bukan prediksi stok, bukan model ML. Belum diverifikasi di web yang di-deploy |
| INT-06 | Cabang fitur dan PR, tanpa merge paksa | P1 | VERIFIED | PR `asah_frontend#5`, `#6` dan `Asah_AE#1` dibuka dari branch baru; DS tidak push ke `main` tim dan tidak merge; ketiganya di-merge oleh pemilik repo masing-masing (13-14 Des) |
| INT-07 | Klien backend live (env, timeout, retry, skema, pesan error) + halaman Data backend | P0 | VERIFIED | `api_client.py` (12 tes), halaman `backend.py` (tes AppTest pesan error), `scripts/uji_integrasi_backend.py` |
| INT-08 | Jaringan Docker ke backend host | P1 | VERIFIED | container membaca backend lewat `host.docker.internal`; `SULTAF_API_*` hanya dari environment |

## QA, deployment, dokumentasi

| ID | Tugas | P | Status | Bukti / kendala |
|---|---|---|---|---|
| QA-01 | Tes otomatis | P0 | VERIFIED | 186 tes OK, 12 Des 2026, lokal dan CI |
| QA-02 | Uji browser | P0 | VERIFIED | Edge 158, LULUS |
| QA-03 | Pemeriksaan rahasia di diff | P0 | VERIFIED | pemindaian diff staged sebelum commit: tidak ada pola kunci/token/kata sandi |
| QA-04 | Review mandiri akhir | P1 | IMPLEMENTED | oleh agen yang sama yang menulis kode; **bukan review independen** |
| QA-05 | CI berjalan di GitHub | P1 | VERIFIED | run `48971360135`: `tes` dan `docker` sukses |
| QA-06 | `docker build`, jalan, tes di container, uji browser, siklus hidup | P2 | VERIFIED | image 1,08 GB, non-root, sehat; 153 tes di container (jumlah saat itu); `reports/bukti_uji_container/` LULUS; restart/stop/down/up/volume diuji; temuan 404 dijelaskan (perilaku Streamlit) di README 18 |
| QA-07 | UAT dengan pengguna | P1 | NOT_STARTED | laporan UAT belum ada |
| DEPLOY-01 | Konfigurasi siap deploy gratis | P2 | IMPLEMENTED | `Dockerfile`, `compose.yaml`, `.env.example` |
| DEPLOY-02 | Deploy | P1 | VERIFIED | Streamlit Community Cloud (gratis), dilakukan pemilik akun: https://asahds-tpopynu9jaidu2yvv6x4mb.streamlit.app; mode publik, app publik; enam halaman dibuka tanpa login dan tanpa galat. Belum diuji: isolasi unggahan di Cloud, mode manajemen terhadap backend ter-deploy |
| DEPLOY-03 | Cek diff sebelum push | P0 | VERIFIED | prosedur dijalankan sebelum tiap commit |
| DOC-01 | README | P0 | VERIFIED | `README.md` 20 bagian |
| DOC-02 | Matriks 21 kriteria | P0 | VERIFIED | `docs/asah_checklist.md` |
| DOC-03 | Matriks SRS | P0 | VERIFIED | `docs/srs_compliance.md` |
| DOC-04 | Kontribusi Project Brief | P0 | IMPLEMENTED | `docs/project_brief_kontribusi_ds.md`; draf, tim yang menggabungkan |
| DOC-05 | PROJECT_STATE | P1 | VERIFIED | `PROJECT_STATE.md` |
