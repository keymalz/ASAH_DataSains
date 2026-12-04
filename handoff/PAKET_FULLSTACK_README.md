# Paket Dataset untuk Full-stack (Akyaz, Zaidaan, Gurat): v0.1.0

**Dari:** Kemal (Data Science) · **Untuk:** tim Full-stack A26-CS130 · **Tanggal:** 4 Des 2026

> ⚠️ **SEMUA DATA DI SINI SINTETIS/SIMULASI.** Katalog, harga, stok, resep, dan transaksi belanja semuanya buatan. Nama dan alamat toko diambil dari sumber publik, tetapi harga dan stoknya sintetis. **Tidak ada nomor telepon** atau kontak pribadi. Selama `is_simulasi = true`, UI wajib menampilkan `label_data`.
>
> **Status: READY FOR HANDOFF (PROPOSED).** Kontrak data v0.2.0 masih **usulan**, bukan kesepakatan. DS tidak mengubah backend, frontend, atau database siapa pun. Keputusan skema dan migrasi tetap milik Full-stack.

---

## 1. Ringkasan isi

| Folder | Isi | Jumlah | Dipakai untuk |
|---|---|---|---|
| `01_master/` | katalog bahan, toko, resep, komposisi resep (format DS) | 61 bahan, 16 toko, 20 resep, 211 komposisi | seed master data |
| `02_usulan_seed_api_test/` | master yang sudah dipetakan ke nama kolom tabel `barang`, `toko`, `barang_dan_toko` di branch `API-test` | 61 / 16 / 436 | seed cepat untuk dev (PROPOSED) |
| `03_harga/` | harga terkini dan riwayat harga penawaran mingguan | 436 / 23.108 | halaman harga & toko |
| `04_transaksi_simulasi/` | contoh **catatan belanja per item** yang diharapkan app hasilkan | 181 permintaan, 4.405 item | menguji alur status item dan dashboard |
| `05_output_dashboard/` | JSON siap tampil (amplop kontrak) + versi CSV | 5 JSON + 6 CSV | kartu dan tabel dashboard manajemen |
| `06_kontrak/` | kontrak data, contoh payload, kamus data, dokumen handoff | - | acuan integrasi |
| `MANIFEST.json` | daftar file, jumlah baris, dan sha256 | - | memastikan file tidak berubah |

---

## 2. Alur data yang diusulkan

```
Koki minta bahan ──► app: permintaan + item (status PENDING)
Staf belanja     ──► app: per item → status, kuantitas_dibeli, harga beli aktual, toko, alasan
                     │
                     ▼ ekspor baca-saja (endpoint atau CSV harian)
DS pipeline      ──► validasi ──► KPI ──► JSON (format 05_output_dashboard/)
                     │
                     ▼ file statis atau endpoint baca-saja
Dashboard manajemen: pengeluaran, item belum terpenuhi, bahan prioritas, harga terkini
```

DS **tidak** membaca database produksi secara langsung.

---

## 3. Penjelasan per folder

### 01_master/

| File | Kunci | Kolom penting |
|---|---|---|
| `katalog_bahan.csv` | `id_bahan` B001–B061 | `nama_bahan` (unik), `alias_nama` (dipisah `\|`), `spesifikasi`, `satuan_baku` (g/ml/butir/lembar), `kategori` |
| `toko.csv` | `id_toko` T01–T16 | `nama_toko` (unik), `tipe_toko`, `alamat`, `kecamatan`, `kab_kota`, `link_maps` |
| `resep_standar.csv` | `recipe_id` | `nama_menu`, `porsi_dasar` |
| `komposisi_resep.csv` | (`recipe_id`, `id_bahan`) | jumlah per porsi dasar dalam satuan baku. 1 baris kosong (R009 roti pita `10 pcs`, belum ada konversi pcs→lembar yang bersumber) |

### 02_usulan_seed_api_test/ (PROPOSED)

Kolom disesuaikan dengan `server/schema.sql` di branch `API-test` (dibaca read-only):

| File | Tabel tujuan | Catatan |
|---|---|---|
| `barang.csv` | `barang(nama, jenis, satuan)` | `jenis` = kategori DS, `satuan` = satuan baku (`g`, bukan default `kg`). `stock` dan `min_stok` **tidak diisi**, karena DS tidak punya data stok |
| `toko.csv` | `toko(nama, jenis, telp)` | **`telp` sengaja kosong.** Skema API-test mewajibkan `telp NOT NULL`, tetapi DS tidak menyimpan atau mengarang nomor telepon. Isi dari data asli, atau longgarkan constraint-nya |
| `barang_dan_toko.csv` | `barang_dan_toko` | pasangan bahan-toko yang pernah ditawarkan (kode DS) |

- Kolom `kode_sumber` berisi kode DS (B001/T01). **Usul:** tambahkan kolom nullable `kode_sumber` di `barang` dan `toko` agar data dari app bisa dipetakan balik ke DS.
- Tidak ada file SQL, karena insert dan migrasinya keputusan Full-stack.

### 03_harga/

**`penawaran_terkini.csv`** (436 pasangan toko-bahan): kondisi terakhir per toko-bahan.
- **Ketersediaan** diambil dari `ketersediaan_observasi_terakhir`: `tersedia` 384, `terbatas` 33, `habis` 18, kosong 1. **Jangan** pakai `ketersediaan_saat_harga`.
- **`status_harga`:** `TERBARU_VALID` 405, dan `FALLBACK_HISTORIS_*` 31. Harga fallback adalah **harga lama** (tampilkan label "harga lama" + `tanggal_harga`).
- Harga kosong = **belum diketahui**, bukan Rp0.

**`riwayat_penawaran.csv`** (23.108 baris): harga penawaran mingguan per toko-bahan, termasuk `flag_outlier_harga`. Ini harga yang **ditawarkan**, bukan harga beli.

### 04_transaksi_simulasi/

**`histori_belanja_simulasi.csv`**: 181 permintaan, 4.405 item, 1 Des 2025–30 Nov 2026. **Satu baris = satu item permintaan.** Ini bentuk data yang DS harapkan bisa diekspor dari app.

| Kolom | Arti |
|---|---|
| `request_id`, `request_item_id` | ID permintaan dan ID item (unik per item) |
| `id_bahan`, `kuantitas_diminta`, `satuan_baku`, `waktu_permintaan` | apa yang diminta dan kapan |
| `status` | `TERBELI_PENUH` 3.850 · `TERBELI_SEBAGIAN` 330 · `GAGAL` 207 · `PENDING` 18 |
| `kuantitas_dibeli` | PENDING = kosong, GAGAL = 0 |
| `harga_aktual_per_satuan`, `total_biaya_aktual` | **harga beli aktual** (bisa kosong bila tidak tercatat) |
| `id_toko_aktual`, `id_toko_dicoba`, `waktu_pembelian` | toko tempat membeli dan toko yang dicoba |
| `alasan_ketidakpenuhan` | `stok_toko_terbatas` 330 · `stok_habis_di_toko` 192 · `spesifikasi_tidak_sesuai` 10 · `tidak_ada_toko_tersedia` 5 |
| `is_simulasi`, `sumber_data` | label |

### 05_output_dashboard/

| File | Untuk tampilan |
|---|---|
| `ringkasan_pengeluaran.json` | kartu total pengeluaran tercatat + cakupan harga, per kategori / toko / bulan |
| `item_belum_terpenuhi.json` | daftar item PENDING/SEBAGIAN/GAGAL 14 hari terakhir + rekap per bahan |
| `bahan_prioritas.json` | label "cek lebih awal" / "siapkan toko cadangan" + alasan |
| `penawaran_terkini.json` | harga & stok terakhir per toko-bahan + `status_harga` |
| `contoh_kpi_uji_manual.json` | **data uji kecil dengan hasil hitung tangan**, untuk acceptance test UI |
| `csv/` | versi CSV dari tabel yang sama |

Setiap JSON memakai **amplop yang sama**:
- `kontrak`, `nama_output`, `jenis_data`, `is_simulasi`, `label_data`
- `periode`, `terakhir_diperbarui`, `generator`, `sumber_data`
- `aturan_null`, `definisi_metrik`, `data`

Angka simulasi (hanya untuk uji tampilan, **bukan kondisi Sultaf**):
- total pengeluaran tercatat Rp369.397.389, dengan cakupan harga 90,8% (jadi angka ini batas bawah);
- terpenuhi penuh 87,8% · sebagian 7,5% · gagal 4,7%.

### 06_kontrak/

| File | Isi |
|---|---|
| `KONTRAK_DATA_ANALITIK.md` | kontrak v0.2.0 **PROPOSED**: field, aturan, opsi perubahan skema dan trade-off-nya |
| `contoh/input_item_belanja.json` | contoh payload ekspor app → DS |
| `contoh/output_*.json` | contoh pendek output DS → app |
| `data_dictionary.md` | arti, tipe, satuan, aturan kosong, dan kunci untuk setiap kolom |
| `FULLSTACK_HANDOFF.md` | dokumen handoff lengkap, termasuk perbandingan skema branch API-test / coba-gurat / AE |

---

## 4. Field yang DS butuhkan dari app (ringkas)

| Field | Wajib | Di API-test sekarang |
|---|---|---|
| `request_item_id` unik per item | ya | **belum ada** (PK komposit `(id_pesanan, id_barang)`) |
| `status_item` per item (PENDING / TERBELI_PENUH / TERBELI_SEBAGIAN / GAGAL) | ya | **belum ada** (status hanya per pesanan) |
| `alasan_tidak_penuh` | untuk SEBAGIAN/GAGAL | **belum ada** |
| `harga_beli_aktual_per_satuan` (> 0 atau null) | tidak | **belum ada** |
| `waktu_permintaan` dengan jam (`+07:00`) | ya | `pesanan.tanggal` hanya tanggal |
| `kuantitas_diminta`, `kuantitas_dibeli`, `id_toko`, `waktu_pembelian` | ya / kondisional | sebagian ada |

**Usulan minimal (hanya menambah kolom):**
- `list_barang_masuk.harga_per_satuan` (nullable);
- `list_barang_pesanan` + `id`, `status_item`, dan `alasan_tidak_penuh`;
- `pesanan.waktu_permintaan`.

Detail dan opsi lain ada di `06_kontrak/KONTRAK_DATA_ANALITIK.md`.

---

## 5. Aturan tampilan (wajib)

1. `null` tampil sebagai **"belum tercatat"**, bukan "Rp0" atau "0%".
2. Total Rp selalu tampil bersama **cakupan harga**.
3. **`label_data` tampil** di setiap halaman yang memakai data `is_simulasi = true`.
4. Harga `is_fallback_historis = true` tampil dengan label **"harga lama"** + tanggal.
5. **Harga penawaran ≠ harga beli.** Pengeluaran hanya dihitung dari harga beli aktual.
6. Tampilkan "Data per `terakhir_diperbarui`".

---

## 6. Kriteria penerimaan integrasi

1. Ekspor app berbentuk `06_kontrak/contoh/input_item_belanja.json` lolos validasi DS tanpa error.
2. App menampilkan `contoh_kpi_uji_manual.json` dengan angka **sama persis** dengan hitungan tangan: Rp350.000, cakupan 66,7%, penuh 50,0%, gagal 25,0%.
3. Aturan tampilan di bagian 5 terpenuhi.
4. Tidak ada `telp` atau kontak pribadi di data yang dikirim ke DS.
5. Kontrak naik dari PROPOSED ke ACCEPTED hanya dengan persetujuan tertulis Full-stack + supervisor.

---

## 7. Keputusan yang dibutuhkan dari Full-stack

1. **Branch basis integrasi dan database:** API-test (SQLite → PostgreSQL) atau coba-gurat (Prisma + PostgreSQL)? App live di Vercel saat ini masih frontend saja (localStorage, tanpa `/api`).
2. **Status dan harga per item** (usulan minimal di bagian 4): setuju?
3. **Tipe ID untuk AE (Gen AI):** AE mewajibkan UUID, sedangkan app memakai integer. Pilihannya: tambah kolom `uuid`, atau AE menerima ID string?
4. **Output DS** disajikan sebagai file statis atau endpoint baca-saja?
5. **`toko.telp NOT NULL`:** dilonggarkan untuk seed dev, atau menunggu data asli?

Silakan balas di grup atau langsung ke Kemal. Paket diperbarui (v0.2) setelah ada keputusan.

---

## 8. Asal-usul

- Sumber: pipeline DS di `data_science/` branch `ds/kemal-data-audit` (https://github.com/Morxidia/asah_kece/tree/ds/kemal-data-audit/data_science).
- Bangun ulang: `python run_pipeline.py`, lalu `python scripts/build_paket_tim.py`.
- Hasilnya deterministik. sha256 setiap file ada di `MANIFEST.json`.
