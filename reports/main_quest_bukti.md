# Bukti Main Quest Data Science (per 4 Des 2026)

Item diambil verbatim (diringkas) dari kolom Data Science, sheet "Tech Stack - 3 LP", `[Asah 2026] Checklist Tech Stack (1).xlsx`.
Status "Terpenuhi" hanya diberikan bila hasilnya bisa ditunjukkan sekarang. Semua bukti memakai data sintetis/simulasi.
Lokasi relatif ke `data_science/` di branch lokal `ds/kemal-data-audit` (belum di-push; tautan GitHub menyusul setelah PR).

| # | Item Main Quest DS | Status | Lokasi bukti | Kekurangan |
|---|---|---|---|---|
| 1 | Mengidentifikasi dan menganalisis bersama tim masalah UMKM dan peran data | Terpenuhi sebagian | Notebook bagian 1; `reports/sumber_dan_scope.md` | Rumusan "peran data" baru dari DS; perlu dibahas dan disetujui tim |
| 2 | Merumuskan pertanyaan bisnis yang dapat dijawab melalui analisis data | Terpenuhi | Notebook bagian 1 (3 pertanyaan) | - |
| 3 | Melakukan seluruh tahapan data wrangling | Terpenuhi | `run_pipeline.py`, `src/sultaf_ds/cleaning.py`, `reports/qa_report.md`, `reports/cleaning_log.csv`, `data/review/review_queue.csv` | Gathering terbatas pada data sintetis; data primer Sultaf belum ada |
| 4 | Mengolah dan menganalisis data untuk menjawab pertanyaan bisnis, dengan penjelasan proses & hasil | Terpenuhi (pada data simulasi) | Notebook bagian 4-6 | Jawaban berlaku untuk skenario simulasi, bukan kondisi Sultaf |
| 5 | Menyajikan temuan dan rekomendasi yang mudah dipahami dan relevan | Terpenuhi sebagian | Notebook bagian "Temuan" tiap pertanyaan; `outputs/integration/bahan_prioritas.json` (kolom `alasan`) | Belum dipresentasikan ke tim/Sultaf |
| 6 | Menyediakan data/hasil analisis yang bisa dipakai anggota lain + cara pakai | Terpenuhi sebagian: **output siap diintegrasikan** | `outputs/integration/`, `outputs/fr09/`, README bagian Output, `reports/handoff.md` | Belum dipakai/diuji di web; format masih usulan |
| 7 | Memeriksa ketepatan data dan hasil analisis sebelum dipakai | Terpenuhi | 24 tes `unittest` lulus; `reports/perbandingan_v1.csv`; `reports/cek_relasi_kunci.csv` (0 relasi putus); `reports/verifikasi_kasus_uji.csv` (272/273 cocok); uji KPI manual (README) | - |

## Item Side Quest yang ikut tersentuh (belum diklaim selesai)

| Item | Status | Bukti |
|---|---|---|
| Kamus data (Penyediaan Data untuk Model AI) | Ada draf otomatis | `reports/data_dictionary.md`, `.csv` |
| Pembagian data training/testing, cegah kebocoran | Dataset disiapkan, model belum dilatih | `outputs/fr09/fr09_kuantitas_mingguan.csv` kolom `split`, fitur hanya dari minggu sebelumnya |
| Data primer UMKM diprioritaskan | Belum: data primer belum ada; alur impor sudah siap | `src/sultaf_ds/client_import.py`, `tests/test_client_import.py` |
| Dasbor interaktif / filter / unggah data | Belum dikerjakan | - |
| Model prediksi & perbandingan model | Belum (milik Fariz); baseline tersedia | `outputs/fr09/baseline_test.csv` |

## Hasil validasi yang benar-benar dijalankan (4 Des 2026)

```
python run_pipeline.py                       -> selesai, 7 langkah
python -m unittest discover -s tests -v      -> Ran 24 tests ... OK
python notebooks\build_notebook.py           -> notebook dijalankan tanpa error
```
