# Handoff DS (Kemal) - 4 Des 2026

Status semua data: **sintetis/simulasi**. Branch kerja: `ds/kemal-data-audit` (lokal, belum di-push).

## 1. Untuk Fariz (FR-09, evaluasi, QA)

**Audit kelayakan model**

| Target | Data yang dibutuhkan | Ada? | Keputusan |
|---|---|---|---|
| Kapan stok habis | stok awal, pemakaian harian, penerimaan barang | Tidak ada di workbook | **Tidak layak** sekarang. Jangan diklaim. |
| Kuantitas permintaan mingguan per bahan | histori permintaan belanja | Hanya simulasi | **Bisa dieksperimenkan** sebagai uji pipeline |
| Harga penawaran mingguan | riwayat penawaran 53 minggu x 16 toko | Ada (sintetis) | Mungkin, tetapi bukan kebutuhan FR-09 |

Use Case UMKM menaruh "peramalan stok otomatis berbasis ML" di luar scope; SRS/Project Plan tetap memuat FR-09.
Usulan: FR-09 = estimasi kuantitas permintaan (regresi), dilaporkan sebagai uji pipeline pada data simulasi.

**Dataset siap pakai:** `outputs/fr09/fr09_kuantitas_mingguan.csv`

* Grain: satu baris per bahan per minggu (Senin). 53 bahan x 53 minggu = 2.809 baris.
* Target: `target_kuantitas_diminta` (satuan baku bahan, lihat `satuan_baku`). Minggu tanpa permintaan = 0
  (benar-benar tidak ada permintaan di simulasi, bukan data hilang).
* Fitur (semua dari masa lalu): `lag_1`, `lag_2`, `rata2_4_minggu_sebelumnya`, `harga_median_penawaran_minggu_lalu`,
  `bulan`, `is_ramadan`, `id_bahan`.
* Split: kolom `split`. Test = 20% minggu terakhir (mulai 2026-09-21, 583 baris). **Jangan dipakai untuk tuning**;
  pakai validasi waktu di dalam train.
* MAE/RMSE **per satuan** (g, ml, butir, lembar). Gram dan butir tidak boleh dirata-rata bersama.
  Alternatif: hitung per bahan lalu laporkan median, atau pakai target relatif.

**Baseline di test set** (`outputs/fr09/baseline_test.csv`), patokan yang harus dikalahkan LR dan Decision Tree:

| satuan | baseline | n | MAE | RMSE | rata-rata target |
|---|---|---|---|---|---|
| g | naif minggu lalu | 517 | 1320,9 | 3295,4 | 1900,5 |
| g | rata-rata 4 minggu | 517 | 1087,2 | 2837,8 | 1900,5 |
| ml | naif minggu lalu | 44 | 2187,5 | 3108,0 | 2014,8 |
| ml | rata-rata 4 minggu | 44 | 1748,1 | 2333,9 | 2014,8 |
| butir / lembar | (n=11, terlalu kecil untuk disimpulkan) | | | | |

Batasan yang wajib ditulis: model akan mempelajari aturan simulator (`simulate.py`), sehingga angka metrik tidak
menggambarkan akurasi di Sultaf. Project Plan masih menulis "MAE/F1-score"; untuk regresi cukup MAE/RMSE (SRS 5.1).

**QA yang bisa Fariz ulang:** `python -m unittest discover -s tests -v` (24 tes) dan `reports/qa_report.md`.

## 2. Untuk Full-stack (Akyaz, Zaidaan, Gurat)

Status: **output siap diintegrasikan, belum diuji di web.** Contoh output: `outputs/integration/*.json` dan `*.csv`.
Format JSON = usulan DS (lihat README bagian Output).

**Temuan dari repo (baca-saja, belum ada yang diubah):**

| Branch | Skema | Catatan untuk data DS |
|---|---|---|
| `API-test` | Express + SQLite (`barang`, `toko`, `pesanan`, `barang_masuk`, ...), ID integer | Belum ada kolom harga realisasi, status item (sebagian/gagal), atau alasan. `min_stok` ada, tetapi pemakaian per hari belum tercatat |
| `coba-gurat` | Next.js + Prisma/Postgres, ID integer | `RestockItem.harga` (nullable) dan `StockMovement` ada: paling dekat dengan kebutuhan histori. `PesananItem` belum punya status/kuantitas dibeli |
| `AE_deployment` | FastAPI Gen AI, `id_bahan`/`id_toko` **UUID** | Fixture memakai UUID; data DS memakai kode `B001`/`T01` |

**Keputusan yang masih terbuka (perlu disepakati di kontrak):**

1. Skema mana yang dipakai MVP (SQLite `API-test` atau Prisma `coba-gurat`)? Tiga branch saat ini tidak kompatibel.
2. Tipe ID: integer, UUID, atau kode `B001`? Usul: DB memakai ID apa pun, tetapi menyimpan `kode_sumber` (`B001`, `T01`)
   agar data DS dan Gen AI bisa dipetakan. Mapping disimpan di `config/id_mapping.csv`.
3. Status: SRS memakai Pending/Belanja/Selesai per permintaan. DS butuh status **per item**
   (`TERBELI_PENUH`, `TERBELI_SEBAGIAN`, `GAGAL`, `PENDING`) agar pertanyaan "tidak terpenuhi" bisa dijawab.
4. Endpoint: file statis yang dibaca Express, atau endpoint `/api/v1/ds/...`? Belum ada yang dibuat.

**Data minimum yang harus disimpan aplikasi agar DS bisa menghitung dari data asli** (per item belanja):
`request_id`, `request_item_id`, `id_bahan`, `waktu_permintaan`, `kuantitas_diminta`, `satuan`, `urgensi`,
`kuantitas_dibeli`, `harga_aktual_per_satuan` (boleh kosong), `id_toko_aktual`, `status_item`,
`alasan_ketidakpenuhan`, `waktu_pembelian`. Harga yang belum dicatat disimpan `NULL`, bukan 0.

## 3. Untuk Oktavian (Gen AI)

* `data/processed/intent_berlabel.csv`: 578 kalimat setelah 17 duplikat teks dihapus dan 71 label diseragamkan.
  Ada **7 label**, sedangkan SRS FR-14 menyebut 4 intent. Perlu dipetakan atau SRS diperbarui.
  Isi label tidak berubah; semua kalimat template (`is_synthetic=True`), sehingga akurasi akan terlalu optimistis.
* `data/processed/kasus_uji_draft.csv`: tidak dibersihkan (kunci evaluasi). 272 dari 273 baris OK berbasis resep cocok dengan
  komposisi bersih. TC009 (roti pita) tidak cocok karena resep menulis `10 pcs` sedangkan satuan baku `lembar`;
  perlu keputusan apakah pcs = lembar untuk roti pita.
* Katalog dengan alias (`alias_nama`, dipisah `|`) siap dikirim sebagai `catalog` ke `/procurement/generate`
  setelah keputusan tipe ID di atas.

## 4. Saat client (Sultaf) merespons

1. Simpan file asli tanpa edit di `data/client_batches/` (di-ignore Git). Catat tanggal terima dan pengirim.
2. Isi `config/id_mapping.csv` untuk nama yang tidak sama dengan katalog, mis. `sultaf,toko,Toko Arab Langganan,T14`.
   Bahan/toko baru yang belum ada di katalog: tambahkan ID baru, jangan pakai ulang ID sintetis.
3. Ubah ke format batch (`nama_bahan_sumber, nama_toko_sumber, tanggal, harga, satuan_harga, ketersediaan`), lalu
   `client_import.import_batch(..., sumber_data="SULTAF_<tanggal>", is_dummy=False)`.
4. Baris yang namanya tidak terpetakan atau tanggalnya tidak terbaca masuk review, **tidak ditebak**.
5. Ledger menyimpan semua versi; batch baru untuk toko+bahan+tanggal yang sama menonaktifkan versi lama
   (kolom `aktif`, `digantikan_oleh_batch`). Impor ulang file identik tidak menambah baris.
   Diuji dengan contoh perubahan harga kapulaga hijau di T14 tanggal 7 Des (`tests/test_client_import.py`).
6. Data client **tidak digabung** dengan histori simulasi. Rekap biaya Sultaf dihitung terpisah dari data client saja.
7. Bila Sultaf hanya mengirim katalog atau daftar harga, status "histori transaksi aktual" tetap **belum tersedia**.

## 5. Data minimum yang masih diminta dari Sultaf

1. Daftar bahan yang benar-benar dibeli + spesifikasi/merek yang diterima (validasi FR-02).
2. Minimal 10 toko langganan + jenis bahan + tautan Maps (FR-05). Kontak pribadi supplier tidak masuk repo.
3. Catatan belanja 4-8 minggu (foto nota atau catatan kertas boleh): tanggal, bahan, jumlah, harga, toko, dan bahan yang tidak didapat.
4. Untuk prediksi stok (bila tetap dikejar): stok awal dan pemakaian per hari/menu untuk bahan prioritas.
5. Konversi kemasan yang dipakai di pasar (berat telur per kg, isi pak roti pita).
6. Konfirmasi gramasi resep standar (data sekarang resep umum, bukan resep Sultaf; resep internal tidak masuk repo publik).
