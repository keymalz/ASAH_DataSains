# Handoff DS (Kemal) - 4 Des 2026 (diperbarui Phase 2)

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

**Dataset siap pakai:** `outputs/fr09/fr09_kuantitas_mingguan.csv`. Spesifikasi yang bisa dibaca mesin ada di `outputs/fr09/fr09_spesifikasi.json`.

* **Grain:** satu baris per bahan per minggu (Senin). 53 bahan x 53 minggu = 2.809 baris.
* **Target:** `target_kuantitas_diminta`, dalam satuan baku bahan (`satuan_baku`). Minggu tanpa permintaan = 0. Artinya memang tidak ada permintaan di simulasi, bukan data hilang.
* **Fitur:** hanya dari minggu-minggu sebelum minggu target.
  - `lag_1`, `lag_2`, `rata2_4_minggu_sebelumnya`, `bulan`, `is_ramadan`, `id_bahan`.
  - `harga_median_penawaran_minggu_lalu`, yang sejak Phase 2 memakai flag outlier **kausal**.
* **Bukan fitur (jangan dipakai):** `info_n_item_minggu_target` (dihitung dari minggu target), `minggu_lengkap`, `split`, dan `sumber_data`.
* **Split** ada di kolom `split`:
  - `train` 2025-12-01 s.d. 2026-09-07: 2.173 baris.
  - `test` 2026-09-14 s.d. 2026-11-23: 583 baris, yaitu 20% minggu **lengkap** terakhir.
  - `dikecualikan_minggu_tidak_lengkap` (2026-11-30, hanya 1 hari data): 53 baris.
  - Test **jangan dipakai untuk tuning**. Untuk tuning, pakai validasi waktu di dalam train.
* **Metrik:** MAE/RMSE dihitung **per satuan** (g, ml, butir, lembar). Gram dan butir tidak boleh dirata-rata bersama.
* **Audit kebocoran** (`reports/audit_kebocoran_fr09.csv`, tes `tests/test_validation.py::TestKebocoranFR09`): 300/300 baris sampel punya fitur yang sama saat dihitung ulang hanya dari data masa lalu. Ada juga tes yang mengubah data masa depan, dan fitur masa lalu tidak ikut berubah.
* **Perubahan dari Phase 1:**
  - Cutoff test bergeser dari 2026-09-21 ke 2026-09-14 karena minggu tidak lengkap dikeluarkan.
  - Fitur harga kini kausal. Phase 1 bocor kecil: 3 dari 2.809 nilai.
  - Kolom `n_item_permintaan` diganti nama menjadi `info_n_item_minggu_target` dan ditandai bukan fitur.

**Baseline di test set** (`outputs/fr09/baseline_test.csv`, run 2026-12-04). Ini patokan yang harus dikalahkan LR dan Decision Tree:

| satuan | baseline | n | MAE | RMSE | rata-rata target |
|---|---|---|---|---|---|
| g | naif minggu lalu | 517 | 1352,8 | 3328,6 | 2023,3 |
| g | rata-rata 4 minggu | 517 | 1092,7 | 2775,5 | 2023,3 |
| ml | naif minggu lalu | 44 | 2237,0 | 3220,6 | 2190,5 |
| ml | rata-rata 4 minggu | 44 | 1802,2 | 2447,5 | 2190,5 |
| butir / lembar | (n=11, terlalu kecil untuk disimpulkan) | | | | |

**Batasan yang wajib ditulis:**
- Model akan mempelajari aturan simulator (`simulate.py`). Karena itu angka metrik tidak menggambarkan akurasi di Sultaf.
- Project Plan masih menulis "MAE/F1-score". Untuk regresi cukup MAE/RMSE (SRS 5.1).

**Peluang baru (belum dicek isinya):** branch `API-test` kini punya tabel `barang_digunakan` dan `list_barang_digunakan` (pemakaian bahan). Bila tabel ini diisi rutin oleh app, target "kapan stok habis" bisa dinilai ulang kelayakannya.

**QA yang bisa Fariz ulang:**
- `python -m unittest discover -s tests -v` (68 tes)
- `reports/qa_report.md`

## 2. Untuk Full-stack (Akyaz, Zaidaan, Gurat)

Status: output **siap diintegrasikan tetapi belum diuji di web**. Format output sekarang punya usulan kontrak tertulis:

* **`contracts/KONTRAK_DATA_ANALITIK.md` (v0.2.0, PROPOSED).** Isinya:
  - ID kanonik dan pemetaannya;
  - data minimum app → DS per item belanja;
  - amplop JSON;
  - definisi KPI beserta denominatornya;
  - aturan null;
  - aturan harga fallback;
  - pemetaan ke skema API-test, coba-gurat, dan AE;
  - 4 opsi perubahan skema beserta trade-off.
* **Contoh JSON:** `contracts/contoh/`. Arah app → DS ada di `input_item_belanja.json`. Arah DS → app ada di `output_*.json`.

**Temuan dari repo** (baca-saja, tidak ada yang diubah):

| Branch (commit) | Skema | Catatan untuk data DS |
|---|---|---|
| `API-test` (`533faea`, 4 Des) | React + Vite; server Node `http` + `node:sqlite` (`schema.sql`); `schema.postgres.sql` padanan produksi; ID integer | Tidak ada harga beli aktual, ID/status/alasan per item. Ada `barang_masuk` (kuantitas diterima) dan `barang_digunakan` (pemakaian). `toko.telp` NOT NULL: **tidak diekspor ke DS** |
| `coba-gurat` (`81eae2b`, 21 Nov) | Next.js + Prisma/Postgres, ID integer | `RestockItem.harga` (nullable) paling dekat dengan harga beli aktual. `PesananItem` tanpa status/kuantitas dibeli |
| `AE_deployment` (`f9e71fc`, 23 Nov) | FastAPI Gen AI, `id_bahan`/`id_toko` **UUID** | `SupplierOffer.price_per_unit_idr` wajib ≥ 0 dan `available` bool. Harga null harus dihilangkan, bukan dikirim 0 |

**Rekomendasi DS (menunggu keputusan tim):**
- Pakai skema API-test sebagai basis dengan perubahan **aditif minimal** (opsi B di kontrak):
  - `harga_per_satuan` (nullable) di `list_barang_masuk`;
  - `id`, `status_item`, dan `alasan_tidak_penuh` di `list_barang_pesanan`;
  - waktu permintaan sebagai timestamp.
- Transport: endpoint ekspor baca-saja atau CSV harian. DS tidak membaca DB produksi.

**Dependensi integrasi:**
1. Keputusan basis skema.
2. Keputusan tipe ID untuk AE.
3. Form input harga dan status per item di UI.
4. Lokasi output DS disajikan: file statis atau endpoint.

## 3. Untuk Oktavian (Gen AI)

* `data/processed/intent_berlabel.csv`: 578 kalimat setelah 17 duplikat teks dihapus dan 71 label diseragamkan.
  Ada **7 label**, sedangkan SRS FR-14 menyebut 4 intent. Perlu dipetakan atau SRS diperbarui.
  Isi label tidak berubah; semua kalimat template (`is_synthetic=True`), sehingga akurasi akan terlalu optimistis.
* `data/processed/kasus_uji_draft.csv` tidak dibersihkan karena menjadi kunci evaluasi. Semua 304 baris dipertahankan dan direkonsiliasi di `reports/rekonsiliasi_kasus_uji.csv`.
  - **A (OK berbasis resep):** 272 cocok, 1 tidak cocok. TC009 (roti pita) gagal karena resep menulis `10 pcs`, sedangkan satuan baku `lembar`.
  - **B (OK bahan langsung):** 7 cocok, 1 **tidak bisa diverifikasi**. TC027 "telur 2 kg" → 32 butir menyiratkan 16 butir/kg, konversi yang **ditolak supervisor**. Kunci kasus ini perlu diubah, misalnya menjadi status klarifikasi, atau Sultaf memberi berat per butir.
  - **C (status non-OK):** 23 konsisten dengan data bersih.
  - Angka "273" di Phase 1 = baris kelompok A saja. Tidak ada kasus yang dibuang.
* AE (`ai_service/models.py`) memakai 4 intent: `procurement_request`, `supplier_inquiry`, `urgent_stockout`, `general_faq`. Dataset DS punya 7 label, dan pemetaannya perlu disepakati.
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

Daftar ini **tidak memblokir pengembangan**. App dan DS tetap bisa jalan dengan data sintetis yang berlabel. Urutannya disusun dari yang paling berdampak dan paling murah bagi Sultaf.

1. **Konversi kemasan:** berat rata-rata telur per kg (butir/kg) dan isi satu pak roti pita (lembar/pak). Data ini membuka TC027 dan harga per satuan baku telur/roti. Faktornya dicatat di `config/konversi_khusus.csv` dengan `sumber` dan `DISETUJUI`.
2. **Daftar bahan yang benar-benar dibeli** beserta spesifikasi atau merek yang diterima (validasi FR-02).
3. **Minimal 10 toko langganan**, jenis bahan, dan tautan Maps (FR-05). Kontak pribadi supplier tidak masuk repo.
4. **Catatan belanja 4–8 minggu.** Foto nota atau catatan kertas boleh. Isinya: tanggal, bahan, jumlah, harga, toko, dan bahan yang tidak didapat.
5. Konfirmasi gramasi resep standar. Data sekarang adalah resep umum, dan resep internal tidak masuk repo publik.
6. (Hanya bila prediksi stok tetap dikejar) stok awal dan pemakaian per hari untuk bahan prioritas.
