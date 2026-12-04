# Handoff DS → Full-stack (Akyaz, Zaidaan, Gurat)

> **Paket siap kirim:** `handoff/paket_fullstack/` (zip: `python scripts/build_paket_tim.py`). Panduan lengkap ada di `paket_fullstack/README.md`.

**Status: READY FOR HANDOFF. Handoff belum dinyatakan selesai.**
- Paket ini belum dibahas dengan Full-stack, belum dipakai, dan belum diuji di app. Status baru berubah menjadi HANDOFF COMPLETED setelah ada konfirmasi tertulis dari Full-stack.
- Kontrak data: `contracts/KONTRAK_DATA_ANALITIK.md` **v0.2.0 PROPOSED**. Dokumen ini adalah usulan, bukan kesepakatan.
- Semua data di bawah adalah **SINTETIS/SIMULASI**. Setiap file membawa label (`label_data`, `is_simulasi`, `is_dummy`, atau `sumber_data`).

Lokasi: branch `ds/kemal-data-audit`, folder `data_science/`. DS tidak mengubah backend, frontend, atau database siapa pun.

---

## 1. Ringkasan dalam 30 detik

- **App → DS.** App menyimpan catatan belanja **per item**: diminta, dibeli, status, harga beli aktual, toko, dan alasan. DS menarik data ini lewat ekspor baca-saja.
- **DS → App.** DS mengembalikan JSON siap tampil: ringkasan pengeluaran, item belum terpenuhi, bahan prioritas, dan penawaran terkini.
- **Aturan emas untuk UI:**
  - `null` ditampilkan sebagai "belum tercatat", bukan 0.
  - Total Rp selalu ditampilkan bersama `cakupan_harga_pct`.
  - `label_data` wajib tampil selama `is_simulasi = true`.

## 2. Dataset yang tersedia

| File | Grain / kunci | Untuk apa |
|---|---|---|
| `data/processed/katalog_bahan.csv` | 1 bahan / `id_bahan` (B001–B061) | Seed tabel bahan: nama, alias, spesifikasi, satuan baku, kategori |
| `data/processed/toko.csv` | 1 toko / `id_toko` (T01–T16) | Seed tabel toko: nama, tipe, alamat publik, link Maps. **Tanpa telepon** |
| `data/processed/resep_standar.csv`, `komposisi_resep.csv` | menu / (resep, bahan) | Hitung kebutuhan bahan per porsi |
| `data/processed/riwayat_penawaran.csv` | (toko, bahan, tanggal) | Riwayat harga penawaran mingguan (bukan harga beli) |
| `data/processed/penawaran_terkini.csv` | (toko, bahan) | Harga & ketersediaan terakhir dengan `status_harga` |
| `data/simulation/histori_belanja_simulasi.csv` | 1 item permintaan / `request_item_id` | Contoh bentuk data transaksi yang diharapkan dari app (4.405 item simulasi) |
| `outputs/integration/*.json` | amplop kontrak | Data untuk dashboard |

**Kamus data:** `reports/data_dictionary.md`. Isinya arti, tipe, satuan, contoh, aturan kosong, dan kunci untuk setiap kolom.

## 3. ID kanonik (usulan)

- Setiap sistem tetap memakai PK-nya sendiri (`barang.id`, `toko.id`).
- Ekspor dari app membawa `id_bahan_app` dan `id_toko_app` sebagai string.
- DS memetakan keduanya ke kode `B001` / `T01` lewat `config/id_mapping.csv`.
- **Usul ringan:** tambahkan kolom `kode_sumber` di `barang` dan `toko` (nullable) agar seed dari katalog DS tetap bisa dirujuk.
- **Keputusan tim:** AE (FastAPI) memakai **UUID**, sedangkan app memakai integer. Lihat bagian 9.

## 4. Alur data

```
Koki minta bahan ──► app: permintaan + item (status PENDING)
Staf belanja     ──► app: per item → status, kuantitas_dibeli, harga beli aktual, toko, alasan
                     │
                     ▼ ekspor baca-saja (GET /api/v1/analitik/item-belanja?sejak=... atau CSV harian)
DS pipeline      ──► validasi (kpi.validasi_item) ──► KPI ──► JSON amplop kontrak
                     │
                     ▼ file statis / endpoint baca-saja
Dashboard manajemen: kartu pengeluaran, daftar item belum terpenuhi, label bahan prioritas
```

DS **tidak** membaca database produksi secara langsung.

## 5. Field database yang dibutuhkan (app → DS)

| Field kontrak | Wajib | Aturan | API-test sekarang |
|---|---|---|---|
| `request_id` | ya | ID permintaan | `pesanan.id` (catatan: terikat ke 1 toko) |
| `request_item_id` | ya | unik per item | **tidak ada**; PK sekarang komposit `(id_pesanan, id_barang)` |
| `id_bahan_app` | ya | PK bahan | `list_barang_pesanan.id_barang` |
| `waktu_permintaan` | ya | ISO 8601 `+07:00` | `pesanan.tanggal` DATE saja (tanpa jam) |
| `kuantitas_diminta` + `satuan` | ya | > 0; satu satuan per bahan | `list_barang_pesanan.jumlah` + `barang.satuan` |
| `status_item` | ya | `PENDING` / `TERBELI_PENUH` / `TERBELI_SEBAGIAN` / `GAGAL` | **tidak ada** (status hanya per pesanan: Menunggu/Selesai) |
| `kuantitas_dibeli` | kondisional | PENDING = null, GAGAL = 0, PENUH = diminta, SEBAGIAN = 0 < x < diminta | bisa diturunkan dari `list_barang_masuk.jumlah` |
| `alasan_tidak_penuh` | untuk SEBAGIAN/GAGAL | `stok_toko_terbatas`, `stok_habis_di_toko`, `spesifikasi_tidak_sesuai`, `tidak_ada_toko_tersedia`, `lainnya` | **tidak ada** |
| `harga_beli_aktual_per_satuan` | tidak | > 0 atau null (bukan 0) | **tidak ada** |
| `id_toko_app`, `waktu_pembelian` | untuk TERBELI | - | `barang_masuk.id_toko`, `barang_masuk.tanggal` |
| `terakhir_diubah` | ya | untuk sinkron inkremental | `created_at`/`updated_at` sebagian |

**Usulan minimal (opsi B di kontrak), hanya menambah kolom:**
- `list_barang_masuk.harga_per_satuan NUMERIC NULL CHECK (harga_per_satuan > 0)`.
- `list_barang_pesanan` ditambah `id` (surrogate), `status_item`, dan `alasan_tidak_penuh`.
- `pesanan.waktu_permintaan TIMESTAMPTZ`.

Opsi lain beserta trade-off-nya ada di kontrak bagian 6. **Keputusan dan migrasinya milik Full-stack.**

Contoh payload: `contracts/contoh/input_item_belanja.json`.

## 6. Output DS → app

| File | Tampilan |
|---|---|
| `ringkasan_pengeluaran.json` | Kartu total pengeluaran tercatat + cakupan harga; per kategori / toko / bulan |
| `item_belum_terpenuhi.json` | Daftar item PENDING/SEBAGIAN/GAGAL 14 hari terakhir + rekap per bahan |
| `bahan_prioritas.json` | Label "cek lebih awal" / "siapkan toko cadangan" + `alasan` dalam teks |
| `penawaran_terkini.json` | Harga & stok terakhir per toko-bahan dengan `status_harga` |

Setiap file memakai amplop yang sama:
- `kontrak`, `nama_output`, `jenis_data`, `is_simulasi`, `label_data`
- `periode`: `mulai`, `selesai`, `zona_waktu`, `basis`
- `terakhir_diperbarui`, `generator`, `sumber_data`
- `aturan_null`, `definisi_metrik`, `data`

Contoh pendek ada di `contracts/contoh/output_*.json`.

## 7. Definisi KPI

| KPI | Rumus | Catatan |
|---|---|---|
| Total pengeluaran tercatat | Σ `total_biaya_aktual` item TERBELI yang harganya ada | **batas bawah**; item tanpa harga tidak dihitung Rp0 |
| Cakupan harga | item terbeli berharga / item terbeli × 100 | 0 item terbeli → null |
| % terpenuhi penuh / sebagian / gagal | jumlah status / item selesai × 100 | item selesai = PENUH + SEBAGIAN + GAGAL; PENDING tidak dihitung; total = 100 ± 0,1 |
| % kuantitas terpenuhi | Σ dibeli / Σ diminta × 100 | hanya per bahan (satu satuan) |
| Pengeluaran per kelompok | Σ biaya per kategori/toko | kelompok tanpa harga sama sekali → null |
| % observasi habis/terbatas | habis+terbatas / observasi **berstatus diketahui** (8 minggu terakhir) | status kosong tidak dihitung |

Nilai simulasi (untuk uji tampilan, **bukan kondisi Sultaf**):
- total Rp369.397.389 dengan cakupan harga 90,8%;
- penuh 87,8%, sebagian 7,5%, gagal 4,7%.

## 8. Status item, harga, null, kesegaran

- **Status per item**, bukan per pesanan. Hanya dengan cara ini "terpenuhi sebagian" bisa dibedakan dari "gagal".
- **Harga penawaran ≠ harga beli aktual.**
  - `penawaran_terkini` hanya berisi harga yang *ditawarkan*.
  - Pengeluaran **hanya** dihitung dari harga beli aktual.
  - Harga `FALLBACK_HISTORIS_*` wajib diberi label "harga lama", ditampilkan bersama `tanggal_harga`. Harga lama tidak membuktikan stok tersedia hari ini.
- **Null:**
  - `null` = belum tercatat.
  - `0` hanya untuk nilai yang benar-benar nol.
  - Harga tidak pernah 0.
  - JSON tidak pernah berisi `NaN`.
- **Kesegaran & asal-usul:** setiap output punya `terakhir_diperbarui` (ISO, WIB), `periode`, `sumber_data`, dan `generator`. UI sebaiknya menampilkan "Data per <terakhir_diperbarui>".

## 9. Skema di repo (dibaca read-only, 4 Des 2026)

| Branch (commit) | Teknologi | Database | ID | Catatan DS |
|---|---|---|---|---|
| `API-test` (`533faea`) | React + Vite; server Node `http` | **SQLite** (`node:sqlite`, `server/schema.sql`) untuk runtime; `server/schema.postgres.sql` = padanan **PostgreSQL** (9 tabel sama) | BIGINT/INTEGER | Paling lengkap: `pesanan`, `barang_masuk`, `barang_digunakan`. `toko.telp` NOT NULL dan tidak diekspor ke DS |
| `coba-gurat` (`81eae2b`) | Next.js + **Prisma** | PostgreSQL | Int | `RestockItem.harga` nullable; ada `StockMovement` dan `Opname`; ada `vercel.json` (cron) |
| `AE_deployment` (`f9e71fc`) | FastAPI (Gen AI) | - | **UUID** | `SupplierOffer.price_per_unit_idr ≥ 0`, `available: bool`. README AE merencanakan "Express /api/v1 + PostgreSQL" |
| `tampilan-gurat` (`503d077`) | React + Vite | - | - | Frontend saja |

**Deployment live (dicek read-only 4 Des):**
- `https://sultaf-restaurant.vercel.app/` menyajikan build Vite berjudul **"tampilan-gurat"**.
- Bundle JS-nya **tidak memanggil `/api/...` sama sekali** dan memakai `localStorage`. Sebaliknya, frontend `API-test` memanggil `/api/barang`, `/api/pesanan`, dan lainnya.
- Kesimpulan: app live **belum** terhubung ke backend atau database mana pun. Commit persisnya tidak bisa dipastikan.
- GitHub repo tidak punya catatan deployment. **Branch basis integrasi = keputusan tim.**

## 10. Kriteria penerimaan integrasi

Integrasi dianggap diterima bila semua ini benar:
1. Ekspor app untuk `contracts/contoh/input_item_belanja.json` lolos `kpi.validasi_item` tanpa error.
2. App mengimpor `outputs/integration/contoh_kpi_uji_manual.json` dan menampilkan angka **sama persis** dengan hitungan tangan: Rp350.000, cakupan 66,7%, penuh 50,0%, gagal 25,0%.
3. Nilai `null` tampil sebagai "belum tercatat", tidak pernah "Rp0" atau "0%".
4. `label_data` tampil di setiap halaman yang memakai data dengan `is_simulasi = true`.
5. Harga dengan `is_fallback_historis = true` tampil dengan label "harga lama" + tanggal.
6. Ketersediaan diambil dari `ketersediaan_observasi_terakhir`, bukan `ketersediaan_saat_harga`.
7. Tidak ada `telp` atau kontak pribadi di data yang dikirim ke DS.
8. Kontrak naik dari PROPOSED ke ACCEPTED hanya dengan persetujuan tertulis Full-stack + supervisor.

## 11. Keputusan yang dibutuhkan dari Full-stack

1. Branch basis integrasi dan database (API-test SQLite→Postgres, atau coba-gurat Prisma)?
2. Setuju menambah status/harga per item (opsi B)?
3. Tipe ID untuk AE: string bebas, atau kolom `uuid`?
4. Output DS disajikan sebagai file statis atau endpoint?
