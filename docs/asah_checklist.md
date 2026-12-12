# Matriks kriteria Asah 2026: kolom Data Science (21 kriteria)

Diperbarui 12 Des 2026. Semua bukti memakai data **sintetis/simulasi**; tidak ada data primer Sultaf.

**Sumber teks kriteria**: `[Asah 2026] Checklist Tech Stack`, sheet "Tech Stack - 3 LP", kolom Data Science. Main Quest F3-F9 (7 butir),
Side Quest F12-F16 (dashboard, 5 butir), F18-F21 (data, 4 butir), F23-F27 (prediktif, 5 butir). Kolom centang di checklist bukan bukti.

**Aturan status**
- **Terpenuhi**: bisa ditunjukkan dan dites sekarang, dalam batas data simulasi yang berlabel.
- **Sebagian**: ada bukti, tetapi ada syarat kriteria yang belum terpenuhi (disebutkan).
- **Belum Terpenuhi**: bukti belum ada. Bila ada persiapan, ditulis, tetapi tidak dihitung sebagai terpenuhi.

**Hasil: 16 Terpenuhi, 4 Sebagian, 1 Belum Terpenuhi (dari 21).** Perubahan sejak versi awal 12 Des: SQ-05 dari Belum menjadi Sebagian (sudah diimplementasi, dites, PR terbuka; belum di-merge/deploy).

## Main Quest (wajib)

| ID | Kriteria (ringkas) | Status | Bukti | Yang belum / catatan |
|---|---|---|---|---|
| MQ-01 (F3) | Mengidentifikasi masalah UMKM bersama tim dan menjelaskan peran data | **Sebagian** | README bagian 3; wawancara 22 Okt 2026; `reports/sumber_dan_scope.md` | Syarat "bersama tim": kesepakatan tertulis tim belum tercatat |
| MQ-02 (F4) | Merumuskan pertanyaan bisnis yang bisa dijawab dengan data | Terpenuhi | Lima pertanyaan (README bagian 3), diimplementasi di `src/sultaf_ds/insight.py`, dites di `tests/test_insight.py`; notebook 3 pertanyaan awal | - |
| MQ-03 (F5) | Seluruh tahap data wrangling | Terpenuhi | `src/sultaf_ds/cleaning.py`, `reports/qa_report.md`, `reports/cleaning_log.csv`, `data/review/lineage_baris_mentah.csv`, `reports/rekonsiliasi_baris.csv`; tes `test_parsers`, `test_pipeline` | Gathering memakai workbook sintetis |
| MQ-04 (F6) | Mengolah dan menganalisis data + menjelaskan proses dan hasil | Terpenuhi | `kpi.py`, `insight.py`, halaman Analitik Bahan/Supplier, `notebooks/01_audit_cleaning_eda.ipynb` | Hasil adalah gambaran data simulasi, bukan temuan bisnis Sultaf |
| MQ-05 (F7) | Menyajikan temuan dan rekomendasi yang mudah dipahami | Terpenuhi | Blok insight: pertanyaan, bukti, interpretasi, rekomendasi, keterbatasan, di setiap halaman dashboard; tes klaim terlarang di `tests/test_insight.py` | Rekomendasi adalah aturan untuk dicek manusia |
| MQ-06 (F8) | Menyediakan data/hasil untuk anggota tim lain + cara pakai | Terpenuhi | `outputs/integration/*`, `outputs/fr09/`, `reports/data_dictionary.md`, `contracts/KONTRAK_DATA_ANALITIK.md`, `handoff/*` | Paket sudah dibuat; konfirmasi tertulis penerima belum dicatat; kontrak berstatus PROPOSED |
| MQ-07 (F9) | Memeriksa ketepatan data dan hasil sebelum dipakai | Terpenuhi | `reports/perbandingan_v1.csv`, `reports/validasi_independen_outlier.csv`, `reports/audit_kebocoran_fr09.csv`, `tests/test_kpi_edge.py` (hitung tangan), `reports/rekonsiliasi_kasus_uji.csv`, tes determinisme | Pemeriksaan terhadap data simulasi |

## Side Quest: dashboard

| ID | Kriteria (ringkas) | Status | Bukti | Yang belum / catatan |
|---|---|---|---|---|
| SQ-01 (F12) | Dasbor interaktif Streamlit | Terpenuhi | `dashboard/app.py` + 6 halaman (+ halaman Data backend bila diaktifkan); `tests/test_dashboard_app.py` (11 tes); uji Edge 1440/768/390 px: `reports/bukti_uji_browser/hasil.json` dan terhadap container Docker: `reports/bukti_uji_container/hasil.json` | Berjalan lokal dan di container; belum di-deploy |
| SQ-02 (F13) | Indikator bisnis dan filter yang relevan | Terpenuhi | KPI di Ringkasan; filter tanggal, kategori, bahan, status, urgensi, supplier konsisten antar halaman (dites propagasinya) | - |
| SQ-03 (F14) | Pembaruan data lewat unggahan atau koneksi | Terpenuhi | Halaman Perbarui data; alur Rp350.000 → Rp460.000, idempoten, batch bermasalah ditolak: `hasil.json` bagian A; ~0,23 detik (FR-18 ≤ 5 s) | Unggahan ke ledger lokal, plus koneksi baca ke backend (halaman Data backend). Koneksi diuji terhadap backend **lokal** berisi data uji fiktif (`reports/bukti_integrasi_backend/`: Rp1.270.000, 7 item, sama dengan SQL mandiri); belum terhadap backend tim yang di-deploy |
| SQ-04 (F15) | Utamakan data primer; bila tidak ada, dummy/publik yang sesuai | **Sebagian** | Data dummy berlabel di dataset, README, dan UI; jalur impor data asli siap (`client_import.py`, `tests/test_client_import.py`) | Data primer Sultaf belum diterima |
| SQ-05 (F16) | Integrasikan dasbor ke aplikasi web bersama Full-stack | **Sebagian** | Diimplementasi di branch `integration/ds-analytics-link`, PR [`Morxidia/asah_frontend#5`](https://github.com/Morxidia/asah_frontend/pull/5): `tsc -b`, build, eslint lolos; dites di browser dengan API lokal (KOKI tanpa menu, MANAJEMEN melihat menu dan tombol membuka dashboard). Cadangan: `integrasi/patches/` | **Belum di-merge** (menunggu tinjauan Full-stack), **belum di-deploy**, tidak ada URL publik; dashboard belum punya login sendiri |

## Side Quest: data

| ID | Kriteria (ringkas) | Status | Bukti | Yang belum / catatan |
|---|---|---|---|---|
| SQ-06 (F18) | Menyepakati kebutuhan dan format data dengan Gen AI; label dummy jelas dengan sumber dan batasan | **Sebagian** | `handoff/GENAI_OKTAVIAN_HANDOFF.md`, `reports/audit_intent.json`, label sintetis di data (`is_synthetic`); usulan `urgent_stockout` (60 kalimat + tantangan beku 40) divalidasi dengan kode latih Gen AI (`reports/validasi_urgent_stockout.json`) dan diajukan sebagai PR [`oktavianprstyd/Asah_AE#1`](https://github.com/oktavianprstyd/Asah_AE/pull/1) | Tahap: disiapkan, divalidasi, diusulkan. **Belum** disepakati, diterima, atau dipakai Gen AI; kesepakatan tertulis dengan Oktavian belum tercatat. Hasil validasi sintetis dan optimistis |
| SQ-07 (F19) | Pelabelan, transformasi, feature engineering | Terpenuhi | Fitur kausal FR-09 (`src/sultaf_ds/outputs.py`, `fr09_loader.py` allowlist), `intent_berlabel.csv` | - |
| SQ-08 (F20) | Kamus data | Terpenuhi | `reports/data_dictionary.md` / `.csv`; tes kamus ledger | - |
| SQ-09 (F21) | Pembagian train/test yang sesuai dan mencegah kebocoran | Terpenuhi | Split kronologis `outputs/fr09/`, `reports/audit_kebocoran_fr09.csv`, `tests/test_forecasting.py` (mengubah target test ×10 tidak mengubah pemilihan); usulan split intent bebas kebocoran `reports/audit_intent.json`; split intent Gen AI sendiri diaudit: 0 dari 130 kalimat uji berkerangka sama dengan data latih | Split intent adalah usulan; kasus tantangan beku `urgent_stockout` dijaga di luar latih untuk Gen AI |

## Side Quest: prediktif

| ID | Kriteria (ringkas) | Status | Bukti | Yang belum / catatan |
|---|---|---|---|---|
| SQ-10 (F23) | Mengembangkan model regresi/forecasting sesuai kebutuhan | Terpenuhi | `src/sultaf_ds/forecasting.py`: Linear Regression, Decision Tree, 2 baseline; target = kuantitas permintaan belanja mingguan | Target bukan stok atau pemakaian |
| SQ-11 (F24) | Feature engineering dan evaluasi pengaruhnya | Terpenuhi | `reports/f24/README.md`, `scripts/uji_f24.py`: fitur harga tanpa pengaruh praktis | Ini reproduksi, bukan uji yang ditetapkan sebelumnya (tertulis di laporan) |
| SQ-12 (F25) | Uji pada data yang tidak dipakai training, metrik sesuai | Terpenuhi | `reports/forecast/metrik_test.csv` (MAE/RMSE per satuan, 583 baris test kronologis) | - |
| SQ-13 (F26) | Bandingkan model dan jelaskan keterbatasan | Terpenuhi | README bagian 13; `reports/forecast/pemilihan_metode.json`, `validasi_bergulir.csv` | Selisih antar metode tidak diuji signifikansinya |
| SQ-14 (F27) | Integrasikan hasil prediksi ke aplikasi web bersama Full-stack | **Belum Terpenuhi** | Persiapan: `outputs/integration/estimasi_permintaan_mingguan.{csv,json}` (61 bahan, status OK / DATA_TIDAK_CUKUP / TIDAK_ADA_RIWAYAT), halaman Prakiraan | Tidak ada integrasi di aplikasi web; tidak ada model ML terpasang |

## Peringatan klaim

Matriks ini tidak membuktikan: penghematan waktu 40%, nol *sold out*, akurasi di lapangan, atau perilaku data Sultaf. Semuanya hipotesis
sampai ada data nyata (lihat `README.md` bagian 19).
