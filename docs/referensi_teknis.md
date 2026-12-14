# Referensi teknis: cleaning, tabel, kontrak output, dan data asli

Berkas ini memindahkan isi teknis README lama. Ringkasan, cara menjalankan, dan evaluasi model ada di [README](../README.md).

Bagian DS tim A26-CS130 (Smart Procurement & Supplier Directory, Sultaf Restaurant).
PIC: Muhammad Kemal Sabda Majid. Eksperimen model FR-09: Fariz (memakai dataset di `outputs/fr09/`).

> **Semua data di folder ini SINTETIS atau SIMULASI.** Katalog, resep, dan harga penawaran berasal dari
> workbook sintetis. Histori belanja dibuat simulator berseed karena histori transaksi Sultaf belum ada.
> Jangan menampilkan angka di sini sebagai kondisi bisnis, pengeluaran, atau harga Sultaf.
> Nama dan alamat toko berasal dari sumber publik; produk, harga, dan stoknya sintetis (data demo).

## Cara menjalankan dari environment baru (Windows PowerShell, dari root repo)

Butuh Python 3.12 (diuji dengan 3.12.10).

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-lock.txt
.\.venv\Scripts\python run_pipeline.py
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python notebooks\build_notebook.py
.\.venv\Scripts\python scripts\build_contract_examples.py
```

- `requirements-lock.txt` berisi versi persis lingkungan yang menghasilkan output Phase 2 (`pip freeze`).
- `requirements.txt` hanya berisi dependensi langsung.
- Waktu jalan pipeline sekitar 25 detik; seluruh tes sekitar 40 detik.

**Input**

| Input | Wajib? | Bila tidak ada |
|---|---|---|
| `data/raw/dataset_sintetis_sultaf_jogja_MENTAH.xlsx` | **wajib** | pipeline berhenti dengan pesan jelas. File ini hanya dibaca; sha256-nya dites |
| `config/enrichment_katalog.csv`, `config/enrichment_toko.csv` | wajib untuk run normal | `ConfigError` + petunjuk menjalankan `scripts/build_enrichment_from_v1.py`. Bisa dilewati dengan `--tanpa-enrichment` (kategori & atribut toko jadi kosong, output tidak ditulis) |
| `config/konversi_khusus.csv` | wajib (boleh tanpa baris data) | `ConfigError`. Hanya baris `DISETUJUI` + `sumber` terisi yang dipakai |
| `data/reference/dataset_sintetis_sultaf_jogja_v1.xlsx` | opsional | langkah pembanding v1 **dilewati dengan pesan**; runtime cleaning tidak pernah membaca v1 (ada tes statisnya) |

Opsi: `--raw <path>`, `--reference <path>`, `--tanpa-enrichment`.

**Enrichment v1 (disetujui supervisor, dengan provenance).**
- Kategori bahan dan atribut toko tidak ada di workbook mentah, sehingga keduanya diekstrak dari v1 oleh `scripts/build_enrichment_from_v1.py`.
- Hash sumber dan hash file hasilnya dicatat di `config/PROVENANCE.json`.
- `--check` memastikan CSV di `config/` masih sama dengan ekstraksi v1. `--write` membuatnya ulang.
- Kolom `sumber_kategori` dan `sumber_alamat` menandai asal setiap nilai.

## Dashboard lokal (FR-16): catatan lama

Berjalan lokal, di Docker, dan live di https://asahds-tpopynu9jaidu2yvv6x4mb.streamlit.app (mode publik, simulasi). Belum terhubung ke aplikasi web yang berjalan (PR #5 sudah di-merge 13 Des; pengisian `VITE_ANALYTICS_URL` di hosting belum diverifikasi).

```powershell
.\.venv\Scripts\python -m pip install -r requirements-dashboard.txt -c requirements-lock.txt
.\.venv\Scripts\python -m streamlit run dashboard\app.py --server.address localhost   # set SULTAF_MODE=lokal untuk fitur lengkap
```

Lalu buka http://localhost:8501. Skenario uji unggah dan angka yang harus muncul: `contracts/contoh/skenario_e2e/README.md`.

- Sumber awal adalah histori **simulasi**; semua angka dihitung oleh `src/sultaf_ds/kpi.py`.
- Halaman **Perbarui data** menerima CSV item belanja. Ledger disimpan di `data/client_batches/` (tidak masuk git).
- `client_import.py` berbeda: ia mengimpor harga penawaran dan tidak mengubah KPI belanja.
- Daftar prioritas adalah aturan, bukan prediksi model, dan memakai data penawaran sintetis.
- Usulan tindakan ada di blok insight tiap halaman (aturan deterministik, untuk dicek manusia); lihat README bagian 10.
- Uji fitur: `scripts/uji_f24.py` (hasil `reports/f24/`). Contoh estimasi mingguan: `scripts/buat_estimasi_mingguan.py`.

## Struktur

| Lokasi | Isi |
|---|---|
| `data/raw/` | Workbook mentah (input, hanya dibaca) |
| `data/reference/` | `dataset_sintetis_sultaf_jogja_v1.xlsx`: pembanding hasil cleaning + sumber ekstraksi enrichment (bukan input runtime) |
| `config/enrichment_*.csv`, `config/PROVENANCE.json` | Kategori bahan & atribut toko (diekstrak dari v1 oleh skrip; hash & asal-usul dicatat) |
| `config/konversi_khusus.csv` | Konversi kemasan yang butuh sumber (mis. kg telur -> butir). Kosong = tidak dikonversi |
| `config/id_mapping.csv` | Peta nama/ID dari data client ke ID internal stabil |
| `src/sultaf_ds/parsers.py` | Aturan parsing harga, satuan, tanggal, teks, boolean |
| `src/sultaf_ds/cleaning.py` | Pipeline cleaning, antrean review, log perubahan, lineage & rekonsiliasi per baris |
| `src/sultaf_ds/enrichment.py` | Memuat & menerapkan `config/` (dipisah dari cleaning), validasi konversi khusus |
| `src/sultaf_ds/validation.py` | Evaluasi independen detektor outlier (anomali suntikan, seed baru) + sensitivitas ambang |
| `src/sultaf_ds/kasus_uji.py` | Rekonsiliasi 304 baris kasus uji Gen AI terhadap data bersih |
| `src/sultaf_ds/compare_reference.py` | Pembanding hasil vs v1 |
| `src/sultaf_ds/simulate.py` | Histori belanja simulasi (seed 20261204) + daftar asumsi |
| `src/sultaf_ds/kpi.py` | Definisi metrik dashboard (satu sumber untuk notebook, JSON, tes) |
| `src/sultaf_ds/outputs.py` | Output JSON/CSV integrasi + dataset FR-09 |
| `src/sultaf_ds/client_import.py` | Impor batch data asli Sultaf, berversi dan idempoten |
| `data/processed/` | Tabel bersih: katalog_bahan, resep_standar, komposisi_resep, toko, riwayat_penawaran, penawaran_terkini, intent_berlabel, kasus_uji_draft |
| `data/review/review_queue.csv` | Baris yang perlu dicek manusia, lengkap dengan nomor baris Excel sumber |
| `data/simulation/` | `histori_belanja_simulasi.csv` + `asumsi_simulasi.json` |
| `outputs/integration/` | Output untuk web (format mengikuti kontrak PROPOSED) |
| `contracts/` | `KONTRAK_DATA_ANALITIK.md` (v0.2.0, PROPOSED) + `contoh/*.json` |
| `handoff/` | Paket handoff per tim (Full-stack, Fariz, Oktavian), draf pesan, draf deskripsi PR |
| `data/evaluation/` | Kasus uji usulan (TC027-R1, PROPOSED). Fixture asli tetap di `data/processed/kasus_uji_draft.csv` |
| `KEMAL_DS_BRIEFING.md` | Panduan belajar + 10 tanya-jawab mentor |
| `src/sultaf_ds/fr09_loader.py` | Loader FR-09 yang hanya mengembalikan fitur allowlist |
| `scripts/` | `build_enrichment_from_v1.py`, `build_contract_examples.py` |
| `outputs/fr09/` | Dataset mingguan untuk eksperimen model + baseline + `fr09_spesifikasi.json` |
| `docs/` | Matriks Asah, kepatuhan SRS, integrasi, kontribusi Project Brief, pelacak implementasi |
| `reports/` | Laporan QA, kamus data, perbandingan v1, cek relasi, rekonsiliasi baris & kasus uji, validasi independen outlier, sensitivitas ambang, audit kebocoran FR-09, log tes, bukti Main Quest, handoff |
| `data/review/lineage_baris_mentah.csv` | Nasib setiap baris mentah: dipertahankan / duplikat digabung / dikeluarkan + alasan |
| `notebooks/01_audit_cleaning_eda.ipynb` | Audit, cleaning, EDA, 3 pertanyaan bisnis (sudah dijalankan, output tersimpan) |

## Kunci (grain) tiap tabel

| Tabel | Satu baris = | Kunci |
|---|---|---|
| katalog_bahan | satu bahan | `id_bahan` |
| resep_standar | satu menu | `recipe_id` |
| komposisi_resep | satu bahan dalam satu resep | `recipe_id + id_bahan` |
| toko | satu toko/pasar | `id_toko` |
| riwayat_penawaran | penawaran satu toko untuk satu bahan pada satu tanggal (mingguan) | `id_toko + id_bahan + tanggal_harga` |
| penawaran_terkini | observasi terakhir + harga valid terakhir per toko-bahan (`status_harga`, `is_fallback_historis`) | `id_toko + id_bahan` |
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
| Tanggal campuran (serial Excel 46034, ISO, `12/01/2026`, `29 Dec 2025`) | Format angka dibaca hari-bulan-tahun; baris ambigu ditandai `flag_tanggal_ambigu` | 2.912 baris ambigu; 0 bacaan alternatif bulan-hari yang jatuh di kalender penawaran, dan 100% tanggal terpakai jatuh di hari Senin (`test_audit_tanggal_ambigu`) |
| Satuan g/gr/gram/G, kg/kilo//kg, ons, 100g, ml/mili/mL, l/ltr | Disamakan ke kode kanonik; dipisah massa, volume, satuan hitung | `TestSatuan` |
| Konversi satuan | Hanya dalam dimensi yang sama. ml<->g, kg<->butir, pak<->lembar, pcs<->lembar **ditolak** dan masuk review | `test_konversi_lintas_dimensi_ditolak`, `test_konversi_tidak_sah_tidak_ditebak` |
| Resep `0.5 kg` dengan kolom satuan `g` | Satuan yang menempel di angka dipakai, dikonversi ke satuan baku, dan ditandai `satuan_di_jumlah_beda_kolom` | `test_konflik_satuan_resep_dikonversi` |
| Satuan resep kosong | Diasumsikan satuan baku katalog, ditandai dan masuk review | review_queue `satuan_kosong` |
| Nama `...Kapulaga hijau`, `TELUR AYAM`, `Fattoush_` | Buang karakter nyasar di tepi; ubah huruf hanya bila seluruhnya kapital/kecil | `TestTeks` |
| Ketersediaan `ada/ready/Y/limited/out of stock/?` | `tersedia` / `terbatas` / `habis` / kosong | `test_boolean_dan_ketersediaan` |
| Harga outlier | Rasio ke median deret toko-bahan ±3 minggu >2,0 atau <0,4 -> ditandai, tidak dihapus. Untuk fitur model dipakai versi **kausal** (median 6 titik sebelumnya) | 104/104 label v1 (**in-sample**, optimistis). Independen (`reports/validasi_independen_outlier.csv`): anomali ≥2,5x atau ≤1/3 tertangkap 100%, alarm palsu 0,02%; ×1,5 dan ×0,5 tidak tertangkap |
| Harga terakhir outlier/kosong | `penawaran_terkini` memakai harga valid sebelumnya berlabel `FALLBACK_HISTORIS_*` + `tanggal_harga` + `umur_harga_hari`; ketersediaan tetap dari observasi terakhir | `test_penawaran_terkini_fallback_tidak_mengaku_terkini` |

Hasil lengkap: `reports/qa_report.md`. Perbandingan dengan v1: `reports/perbandingan_v1.csv`.

## Output untuk Full-stack (status: output siap diintegrasikan, BELUM diuji di web)

Format mengikuti **kontrak PROPOSED** `contracts/KONTRAK_DATA_ANALITIK.md` (v0.2.0, belum disetujui tim).
Kontrak itu juga memuat data minimum yang perlu disimpan app (arah app -> DS) dan pemetaan ke skema
API-test / coba-gurat / AE. Setiap JSON punya amplop yang sama (`kontrak`, `nama_output`, `jenis_data`,
`is_simulasi`, `label_data`, `periode{mulai,selesai,zona_waktu,basis}`, `terakhir_diperbarui`, `generator`,
`sumber_data`, `aturan_null`, `definisi_metrik`, `data`). Contoh pendek: `contracts/contoh/`.

| File | Untuk tampilan | Isi `data` |
|---|---|---|
| `ringkasan_pengeluaran.json` | Kartu rekap pengeluaran di dashboard manajemen | `ringkasan`, `per_kategori`, `per_toko`, `per_bulan` |
| `item_belum_terpenuhi.json` | Daftar item sebagian/gagal/pending | `item_14_hari_terakhir`, `per_bahan` |
| `bahan_prioritas.json` | Label "cek lebih awal" / "siapkan toko cadangan" (FR-17) | daftar bahan + `alasan` |
| `penawaran_terkini.json` | Harga & ketersediaan terakhir per toko-bahan | baris dengan `status_harga`, `is_fallback_historis`, `umur_harga_hari` |
| `contoh_kpi_uji_manual.json` | Uji integrasi: angka harus sama dengan hitung tangan (`jenis_data` = UJI_MANUAL) | ringkasan 4 item uji |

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
Kasus tepi lain (dataset kosong, semua harga kosong, kuantitas sebagian, satuan campur, transaksi ganda,
denominator nol) diuji di `tests/test_kpi_edge.py`.

## Data asli dari Sultaf

Lihat `reports/handoff.md` bagian "Saat client merespons". Ringkasnya: simpan file apa adanya di
`data/client_batches/`, isi `config/id_mapping.csv`, lalu impor dengan `client_import.import_batch`
(contoh dan uji: `tests/test_client_import.py`). Data client tidak pernah digabung dengan data simulasi.
`.gitignore` mencegah file client ter-commit; jangan unggah nota, kontak supplier, atau harga kontrak ke repo publik.

## Jalankan dengan Docker

Docker Desktop harus menyala. Dari folder ini:

```powershell
docker compose up --build
```

Buka http://localhost:8501. Isi image memakai data SIMULASI. Unggahan disimpan di volume `ledger`; `docker compose down -v` menghapusnya.
