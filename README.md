# Data Science Sultaf: Audit, Cleaning, EDA, dan Output Integrasi

Bagian DS tim A26-CS130 (Smart Procurement & Supplier Directory, Sultaf Restaurant).
PIC: Muhammad Kemal Sabda Majid. Eksperimen model FR-09: Fariz (memakai dataset di `outputs/fr09/`).

> **Semua data di folder ini SINTETIS atau SIMULASI.** Katalog, resep, dan harga penawaran berasal dari
> workbook sintetis. Histori belanja dibuat simulator berseed karena histori transaksi Sultaf belum ada.
> Jangan menampilkan angka di sini sebagai kondisi bisnis, pengeluaran, atau harga Sultaf.
> Nama dan alamat toko berasal dari sumber publik; produk, harga, dan stoknya sintetis (data demo).

## Cara menjalankan (Windows PowerShell, dari folder `data_science`)

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python run_pipeline.py
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python notebooks\build_notebook.py
```

`run_pipeline.py` membaca `data/raw/dataset_sintetis_sultaf_jogja_MENTAH.xlsx` (tidak pernah diubah;
sha256 diperiksa di tes) dan menulis ulang semua output. Waktu jalan sekitar 25 detik.
Opsi: `--raw <path>` untuk workbook lain, `--reference <path>` untuk file pembanding.

## Struktur

| Lokasi | Isi |
|---|---|
| `data/raw/` | Workbook mentah (input, hanya dibaca) |
| `data/reference/` | `dataset_sintetis_sultaf_jogja_v1.xlsx`, hanya untuk pembanding hasil cleaning |
| `config/enrichment_*.csv` | Kategori bahan & atribut toko (tidak ada di file mentah; diambil dari v1, sumbernya ditulis) |
| `config/konversi_khusus.csv` | Konversi kemasan yang butuh sumber (mis. kg telur -> butir). Kosong = tidak dikonversi |
| `config/id_mapping.csv` | Peta nama/ID dari data client ke ID internal stabil |
| `src/sultaf_ds/parsers.py` | Aturan parsing harga, satuan, tanggal, teks, boolean |
| `src/sultaf_ds/cleaning.py` | Pipeline cleaning, antrean review, log perubahan |
| `src/sultaf_ds/compare_reference.py` | Pembanding hasil vs v1 |
| `src/sultaf_ds/simulate.py` | Histori belanja simulasi (seed 20261204) + daftar asumsi |
| `src/sultaf_ds/kpi.py` | Definisi metrik dashboard (satu sumber untuk notebook, JSON, tes) |
| `src/sultaf_ds/outputs.py` | Output JSON/CSV integrasi + dataset FR-09 |
| `src/sultaf_ds/client_import.py` | Impor batch data asli Sultaf, berversi dan idempoten |
| `data/processed/` | Tabel bersih: katalog_bahan, resep_standar, komposisi_resep, toko, riwayat_penawaran, penawaran_terkini, intent_berlabel, kasus_uji_draft |
| `data/review/review_queue.csv` | Baris yang perlu dicek manusia, lengkap dengan nomor baris Excel sumber |
| `data/simulation/` | `histori_belanja_simulasi.csv` + `asumsi_simulasi.json` |
| `outputs/integration/` | Contoh output untuk web (USULAN format) |
| `outputs/fr09/` | Dataset mingguan untuk eksperimen model + baseline |
| `reports/` | Laporan QA, kamus data, perbandingan v1, cek relasi, verifikasi kasus uji, dokumen handoff |
| `notebooks/01_audit_cleaning_eda.ipynb` | Audit, cleaning, EDA, 3 pertanyaan bisnis (sudah dijalankan, output tersimpan) |

## Kunci (grain) tiap tabel

| Tabel | Satu baris = | Kunci |
|---|---|---|
| katalog_bahan | satu bahan | `id_bahan` |
| resep_standar | satu menu | `recipe_id` |
| komposisi_resep | satu bahan dalam satu resep | `recipe_id + id_bahan` |
| toko | satu toko/pasar | `id_toko` |
| riwayat_penawaran | penawaran satu toko untuk satu bahan pada satu tanggal (mingguan) | `id_toko + id_bahan + tanggal_harga` |
| penawaran_terkini | penawaran valid terbaru per toko-bahan | `id_toko + id_bahan` |
| intent_berlabel | satu kalimat berlabel (Gen AI) | `text` |
| kasus_uji_draft | satu bahan yang diharapkan dalam satu kasus uji | `case_id + expected_id_bahan` (tidak diubah) |
| histori_belanja_simulasi | satu item permintaan belanja | `request_item_id` |

Pengulangan `id_toko` atau `id_bahan` di riwayat penawaran **bukan duplikat**: itu riwayat harga mingguan.
Duplikat hanya bila toko, bahan, dan tanggal sama.

## Aturan cleaning yang perlu bisa dijelaskan

| Masalah | Aturan | Bukti |
|---|---|---|
| Harga `Rp 55.000`, `Rp55,000`, `55rb`, `55000.00` | Hapus `Rp`; `rb/ribu/k` x1000; pemisah diikuti 3 digit = ribuan; 1-2 digit = desimal | `tests/test_parsers.py::TestHarga` |
| Harga `0`, `-`, `N/a`, kosong | Tidak diketahui (NaN), **bukan 0** | `test_harga_kosong_tidak_diisi_nol` |
| Tanggal campuran (serial Excel 46034, ISO, `12/01/2026`, `29 Dec 2025`) | Format angka dibaca hari-bulan-tahun | 100% tanggal hasil parsing jatuh di hari Senin (pola mingguan), sehingga pembacaan bulan-hari bisa ditolak |
| Satuan g/gr/gram/G, kg/kilo//kg, ons, 100g, ml/mili/mL, l/ltr | Disamakan ke kode kanonik; dipisah massa, volume, satuan hitung | `TestSatuan` |
| Konversi satuan | Hanya dalam dimensi yang sama. ml<->g, kg<->butir, pak<->lembar, pcs<->lembar **ditolak** dan masuk review | `test_konversi_lintas_dimensi_ditolak`, `test_konversi_tidak_sah_tidak_ditebak` |
| Resep `0.5 kg` dengan kolom satuan `g` | Satuan yang menempel di angka dipakai, dikonversi ke satuan baku, dan ditandai `satuan_di_jumlah_beda_kolom` | `test_konflik_satuan_resep_dikonversi` |
| Satuan resep kosong | Diasumsikan satuan baku katalog, ditandai dan masuk review | review_queue `satuan_kosong` |
| Nama `...Kapulaga hijau`, `TELUR AYAM`, `Fattoush_` | Buang karakter nyasar di tepi; ubah huruf hanya bila seluruhnya kapital/kecil | `TestTeks` |
| Ketersediaan `ada/ready/Y/limited/out of stock/?` | `tersedia` / `terbatas` / `habis` / kosong | `test_boolean_dan_ketersediaan` |
| Harga outlier | Rasio ke median deret toko-bahan ±3 minggu >2,0 atau <0,4 -> ditandai, tidak dihapus | 104/104 label anomali v1 tertangkap, 0 alarm palsu |

Hasil lengkap: `reports/qa_report.md`. Perbandingan dengan v1: `reports/perbandingan_v1.csv`.

## Output untuk Full-stack (status: output siap diintegrasikan, BELUM diuji di web)

Format adalah **usulan**. Kontrak DS <-> Express belum disepakati, dan tiga branch repo memakai skema berbeda
(lihat `reports/handoff.md`). Setiap JSON punya amplop yang sama:

```json
{
  "schema_version": "0.1.0-usulan",
  "nama_output": "ringkasan_pengeluaran",
  "label_data": "DATA SIMULASI/DEMO - bukan data operasional atau keuangan Sultaf Restaurant",
  "is_simulasi": true,
  "periode": {"mulai": "2025-12-01", "selesai": "2026-11-30"},
  "sumber_data": ["SIMULASI_v1 (seed 20261204) - data demo, bukan transaksi Sultaf"],
  "dibuat_pada": "2026-12-04T16:46:33+07:00",
  "definisi_metrik": {"cakupan_harga_pct": "item_terbeli_dengan_harga / item_terbeli x 100 ..."},
  "data": {}
}
```

| File | Untuk tampilan | Isi `data` |
|---|---|---|
| `ringkasan_pengeluaran.json` | Kartu rekap pengeluaran di dashboard manajemen | `ringkasan`, `per_kategori`, `per_toko`, `per_bulan` |
| `item_belum_terpenuhi.json` | Daftar item sebagian/gagal/pending | `item_14_hari_terakhir`, `per_bahan` |
| `bahan_prioritas.json` | Label "cek lebih awal" / "siapkan toko cadangan" (FR-17) | daftar bahan + `alasan` |
| `contoh_kpi_uji_manual.json` | Uji integrasi: angka harus sama dengan hitung tangan | ringkasan 4 item uji |

Aturan tampilan: (1) total Rp selalu disertai `cakupan_harga_pct`, mis. "Rp350.000 (harga tercatat 2 dari 3 item)";
(2) nilai `null` ditampilkan "belum dicatat", bukan 0; (3) label `label_data` tampil di halaman selama data masih simulasi.

## Uji KPI manual (bisa dihitung tangan)

`tests/fixtures/transaksi_uji_manual.csv`, satu permintaan `REQ-UJI-001`, 4 item:

| Item | Status | Dibeli | Harga/satuan | Biaya |
|---|---|---|---|---|
| Beras basmati | TERBELI_PENUH | 5.000 g | Rp55/g | Rp275.000 |
| Kapulaga hijau | TERBELI_SEBAGIAN | 300 dari 500 g | Rp250/g | Rp75.000 |
| Telur ayam | TERBELI_PENUH | 30 butir | belum dicatat | tidak diketahui |
| Saffron | GAGAL | 0 g | - | - |

Hitung tangan: total pengeluaran tercatat = 275.000 + 75.000 = **Rp350.000**; cakupan harga = 2 item berharga /
3 item terbeli = **66,7%**; terpenuhi penuh = 2/4 = **50,0%**; gagal = 1/4 = **25,0%**.
`outputs/integration/contoh_kpi_uji_manual.json` dan `TestKpiManual` menghasilkan angka yang sama.

## Data asli dari Sultaf

Lihat `reports/handoff.md` bagian "Saat client merespons". Ringkasnya: simpan file apa adanya di
`data/client_batches/`, isi `config/id_mapping.csv`, lalu impor dengan `client_import.import_batch`
(contoh dan uji: `tests/test_client_import.py`). Data client tidak pernah digabung dengan data simulasi.
`.gitignore` mencegah file client ter-commit; jangan unggah nota, kontak supplier, atau harga kontrak ke repo publik.
