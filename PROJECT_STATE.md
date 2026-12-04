# PROJECT_STATE: Data Science Sultaf (A26-CS130)

Catatan kontinuitas untuk sesi kerja berikutnya. File ini hanya mencatat keadaan; instruksi tim tetap mengikuti README repo dan arahan supervisor.

| | |
|---|---|
| Diperbarui | 2026-12-04 |
| Fase sekarang | **Phase 2 (Validation & Hardening) selesai, MENUNGGU review supervisor.** Phase 3 belum boleh dimulai. |
| Branch | `ds/kemal-data-audit` (lokal; **belum di-push**) |
| Commit | baseline Phase 1 = `abc51dd`; commit Phase 2 = commit yang memuat file ini (`git log -1 -- data_science/PROJECT_STATE.md`) |
| PIC | Muhammad Kemal Sabda Majid (DS) |

## Keputusan yang berlaku

| Keputusan | Status | Implementasi |
|---|---|---|
| Workbook v1 dipakai untuk enrichment kategori bahan & atribut toko, dengan dependensi dan provenance eksplisit | DISETUJUI | `config/enrichment_*.csv`, `config/PROVENANCE.json`, `scripts/build_enrichment_from_v1.py`; runtime tidak membaca v1 |
| Harga valid sebelumnya sebagai fallback historis bila harga terbaru outlier/kosong, **bukan** harga terkini terverifikasi | DISETUJUI | `penawaran_terkini`: `status_harga`, `is_fallback_historis`, `tanggal_harga`, `umur_harga_hari`, `catatan_harga`; ketersediaan hanya dari observasi terakhir |
| Dataset sintetis untuk development/testing/demo | DISETUJUI | Semua output berlabel `jenis_data`, `is_simulasi`, `label_data` |
| Commit ke branch lokal | DISETUJUI | - |
| Menebak konversi telur kg→butir atau roti pita pak→lembar | **DITOLAK** | `config/konversi_khusus.csv` kosong; hanya baris `DISETUJUI` + `sumber` yang dipakai; TC027 = TIDAK_BISA_DIVERIFIKASI |
| Push, merge, deploy, ubah DB produksi, implementasi frontend | **HOLD** | Tidak dilakukan |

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

1. **Git safety.** Baseline commit `abc51dd`; `.gitignore` mencakup venv, cache, dan data client.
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

## Hasil tes terakhir (2026-12-04)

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
- Dasbor (F12/F13/F16) belum dikerjakan karena HOLD.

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

## Langkah berikutnya yang disarankan

1. Supervisor mereview Phase 2.
2. Kirim kontrak PROPOSED ke Full-stack & Oktavian untuk dibahas.
3. Kirim laporan kemajuan individu sebelum 6 Des 23.59 WIB.

Jangan memulai Phase 3 sebelum disetujui.
