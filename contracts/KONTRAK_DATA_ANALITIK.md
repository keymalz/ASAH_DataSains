# Kontrak Data Analitik Sultaf: `sultaf-analitik-ds`

| | |
|---|---|
| Versi | **0.2.0** |
| Status | **PROPOSED**. Belum disetujui tim. Tidak ada backend, frontend, atau database yang diubah. |
| Pemilik draf | Data Science (Kemal) |
| Perlu persetujuan | Full-stack (pemilik skema & API), Gen AI (Oktavian, untuk ID & penawaran), ML (Fariz, untuk histori) |
| Dibuat | 2026-12-04 |
| Contoh JSON | `contracts/contoh/*.json` (dibuat ulang oleh `python scripts/build_contract_examples.py`) |

Kontrak ini menjawab dua hal:

1. **App → DS.** Data minimum yang perlu disimpan aplikasi supaya KPI pengadaan dan dataset FR-09 bisa dihitung dari transaksi nyata, bukan simulasi.
2. **DS → App.** Bentuk JSON yang dihasilkan DS untuk dashboard.

Saat ini semua output DS berasal dari data **sintetis/simulasi**. Tandanya ada di `jenis_data`, `is_simulasi`, dan `label_data`.

---

## 1. Prinsip

1. **Grain = item permintaan.** Satu baris adalah satu bahan dalam satu permintaan. Status, kuantitas dibeli, dan harga aktual dicatat **per item**, bukan per pesanan. Dengan grain ini pesanan yang terpenuhi sebagian bisa dibedakan dari yang gagal.
2. **Harga penawaran ≠ harga beli aktual.**
   - `harga_penawaran_*` adalah harga yang ditawarkan toko (riwayat penawaran).
   - `harga_beli_aktual_*` adalah harga yang benar-benar dibayar.
   - KPI pengeluaran **hanya** memakai harga beli aktual.
3. **`null` ≠ 0.**
   - `null` berarti belum tercatat, tidak diketahui, atau tidak berlaku.
   - `0` hanya dipakai bila nilainya benar-benar nol, misalnya `kuantitas_dibeli` untuk item `GAGAL`.
   - Harga tidak boleh 0. Harga yang belum diketahui = `null`.
4. **Tidak ada konversi tebakan.**
   - Konversi hanya dilakukan di dalam dimensi yang sama (g↔kg, ml↔l).
   - kg↔butir dan pak↔lembar butuh faktor bersumber yang disetujui di `config/konversi_khusus.csv`.
5. **Provenance wajib.** Setiap output membawa `sumber_data`, `jenis_data`, `terakhir_diperbarui`, dan `generator`.
6. **Data pribadi tidak masuk analitik.** `toko.telp`, kontak pribadi supplier, PIN atau hash user tidak diekspor ke DS dan tidak masuk repo.

## 2. Identitas (ID kanonik)

| Entitas | ID di DS | API-test (Postgres) | coba-gurat (Prisma) | AE_deployment (FastAPI) |
|---|---|---|---|---|
| Bahan | `kode_bahan` `B001`…`B061` (string) | `barang.id` BIGINT | `BahanBaku.id` Int | `id_bahan` **UUID** |
| Toko | `kode_toko` `T01`…`T16` | `toko.id` BIGINT | `Toko.id` Int | `id_toko` **UUID** |
| Permintaan | `request_id` (string) | `pesanan.id` (catatan: `pesanan` terikat ke **satu toko**) | `PesananBelanja.id` | - |
| Item permintaan | `request_item_id` (string unik) | **tidak ada**; PK komposit `(id_pesanan, id_barang)` | `PesananItem.id` | - |
| Resep | `recipe_id` `R001`… | tidak ada | tidak ada | `recipe_id` string |

**Usulan:**

- Setiap sistem tetap memakai PK-nya sendiri.
- Payload app → DS selalu membawa `id_bahan_app` dan `id_toko_app` (PK aplikasi, dikirim sebagai string).
- DS memetakan ID tersebut ke `kode_bahan` dan `kode_toko` lewat `config/id_mapping.csv` (kolom `sistem_sumber, entitas, kunci_sumber, id_internal`).
- Bila ID belum ada di peta, DS mencoba mencocokkan nama atau alias katalog dan mencatatnya di laporan review. DS tidak menebak diam-diam.
- **Keputusan tim yang diperlukan:** AE memakai UUID, app memakai integer. Pilihannya:
  - (a) AE menerima `id` string apa pun, atau
  - (b) app menambah kolom `uuid`.

  Opsi (a) lebih murah karena hanya mengubah validasi pydantic.

## 3. App → DS: `item_belanja` (data minimum yang perlu disimpan)

| Field | Tipe | Wajib | Aturan |
|---|---|---|---|
| `request_id` | string | ya | ID permintaan |
| `request_item_id` | string | ya | unik; satu bahan boleh muncul 2x dalam satu permintaan bila spesifikasinya beda |
| `id_bahan_app` | string | ya | PK bahan di aplikasi |
| `waktu_permintaan` | ISO 8601 `+07:00` | ya | kapan koki meminta, bukan kapan dibeli |
| `urgensi` | `normal`/`urgent` | tidak | null bila tidak dicatat |
| `kuantitas_diminta` | number > 0 | ya | dalam `satuan` |
| `satuan` | string | ya | satuan bahan di aplikasi (`barang.satuan`); harus sama untuk satu bahan |
| `status_item` | enum | ya | `PENDING`, `TERBELI_PENUH`, `TERBELI_SEBAGIAN`, `GAGAL` |
| `kuantitas_dibeli` | number ≥ 0 / null | kondisional | `PENDING` → null; `GAGAL` → 0; `PENUH` → = diminta; `SEBAGIAN` → 0 < x < diminta |
| `alasan_tidak_penuh` | enum / null | kondisional | wajib untuk `SEBAGIAN`/`GAGAL`: `stok_toko_terbatas`, `stok_habis_di_toko`, `spesifikasi_tidak_sesuai`, `tidak_ada_toko_tersedia`, `lainnya` |
| `harga_beli_aktual_per_satuan` | number > 0 / null | tidak | harga per `satuan` yang benar-benar dibayar; null = belum dicatat |
| `total_biaya_aktual` | number > 0 / null | tidak | = harga × kuantitas_dibeli (toleransi Rp1); null bila harga null |
| `id_toko_app` | string / null | kondisional | toko tempat membeli; wajib untuk status TERBELI |
| `waktu_pembelian` | ISO 8601 / null | kondisional | wajib untuk status TERBELI |
| `terakhir_diubah` | ISO 8601 | ya | untuk sinkronisasi inkremental |

Validasi DS (`kpi.validasi_item`) menolak data yang melanggar aturan di atas (status tidak dikenal, duplikat `request_item_id`, harga 0, total ≠ harga × qty, satuan campur per bahan). Contoh: `contoh/input_item_belanja.json`.

## 4. DS → App: output analitik

Semua output memakai **amplop** yang sama:

```json
{
  "kontrak": {"nama": "sultaf-analitik-ds", "versi": "0.2.0", "status": "PROPOSED", "dokumen": "..."},
  "nama_output": "ringkasan_pengeluaran",
  "jenis_data": "SIMULASI | SINTETIS | UJI_MANUAL | CLIENT",
  "is_simulasi": true,
  "label_data": "teks label yang WAJIB tampil di UI bila is_simulasi = true",
  "periode": {"mulai": "2025-12-01", "selesai": "2026-11-30", "zona_waktu": "Asia/Jakarta (WIB)", "basis": "waktu_permintaan"},
  "terakhir_diperbarui": "2026-12-04T17:18:44+07:00",
  "generator": "data_science/run_pipeline.py",
  "sumber_data": ["..."],
  "aturan_null": "null = tidak diketahui / belum tercatat, BUKAN 0 ...",
  "definisi_metrik": {"nama_metrik": "rumus + denominator"},
  "data": {}
}
```

Semua JSON ditulis dengan `allow_nan=False`, jadi tidak ada `NaN` atau `Infinity`, hanya `null`.

| `nama_output` | Isi | Contoh |
|---|---|---|
| `ringkasan_pengeluaran` | total pengeluaran tercatat, cakupan harga, % penuh/sebagian/gagal, per kategori/toko/bulan | `contoh/output_ringkasan_pengeluaran.json` |
| `item_belum_terpenuhi` | item PENDING/SEBAGIAN/GAGAL 14 hari terakhir + rekap per bahan | `contoh/output_item_belum_terpenuhi.json` |
| `bahan_prioritas` | bahan yang perlu dicek lebih awal / supplier cadangan + alasan teks | `outputs/integration/bahan_prioritas.json` |
| `penawaran_terkini` | per (toko, bahan): observasi terakhir + harga valid terakhir dengan `status_harga` | `contoh/output_penawaran_terkini.json` |

### 4.1 Definisi KPI (ringkas; versi lengkap ada di `definisi_metrik` tiap file)

| KPI | Rumus | Denominator / catatan |
|---|---|---|
| `total_pengeluaran_tercatat_idr` | Σ `total_biaya_aktual` item TERBELI dengan harga | batas bawah; tampilkan bersama `cakupan_harga_pct` |
| `cakupan_harga_pct` | item terbeli berharga / item terbeli × 100 | item terbeli = 0 → `null` |
| `pct_terpenuhi_penuh`, `pct_terbeli_sebagian`, `pct_gagal` | jumlah status / item selesai × 100 | item selesai = PENUH+SEBAGIAN+GAGAL (PENDING tidak dihitung); jumlah ketiganya = 100 ± 0,1 |
| `pct_kuantitas_terpenuhi` | Σ dibeli / Σ diminta × 100 | hanya per bahan (satu satuan); diminta = 0 → `null` |
| pengeluaran per kategori/toko | Σ biaya per kelompok | kelompok tanpa satu pun harga → `null`, bukan Rp0 |
| `pct_obs_habis_atau_terbatas` | observasi `habis`/`terbatas` / observasi berstatus **diketahui** × 100 (8 minggu terakhir) | status kosong tidak dihitung; semua kosong → `null` |
| `n_toko_tersedia_minggu_terakhir` | jumlah toko `tersedia` di minggu penawaran terakhir | disertai `n_toko_status_tidak_diketahui_minggu_terakhir` |

Setiap angka di atas diuji terhadap hitungan tangan di `tests/test_kpi_edge.py`, termasuk kasus dataset kosong, semua harga kosong, kuantitas sebagian, satuan campur, transaksi ganda, dan denominator nol.

### 4.2 Aturan `penawaran_terkini` (keputusan supervisor Phase 2)

| `status_harga` | Arti | Cara tampil di UI |
|---|---|---|
| `TERBARU_VALID` | harga dari observasi terakhir | tampilkan normal |
| `FALLBACK_HISTORIS_OUTLIER` | harga terakhir ditandai outlier; dipakai harga valid sebelumnya | label **"harga lama"** + `tanggal_harga` + `umur_harga_hari`; **bukan harga terkini terverifikasi** |
| `FALLBACK_HISTORIS_HARGA_KOSONG` | harga terakhir kosong; dipakai harga valid sebelumnya | sama seperti di atas |
| `TIDAK_ADA_HARGA_VALID` | tidak ada harga valid di seluruh riwayat | jangan tampilkan angka |

Ketersediaan stok **hanya** boleh diambil dari `ketersediaan_observasi_terakhir`. Harga lama tidak membuktikan stok tersedia hari ini. Kolom `ketersediaan_saat_harga` hanya untuk konteks historis.

Hasil run 2026-12-04 (data sintetis): 405 TERBARU_VALID, 28 FALLBACK_HISTORIS_HARGA_KOSONG, 3 FALLBACK_HISTORIS_OUTLIER.

## 5. Pemetaan skema DS ↔ aplikasi

### 5.1 API-test (`server/schema.sql` SQLite untuk runtime, `server/schema.postgres.sql` padanan produksi; commit `533faea` 2026-12-04)

| Kebutuhan kontrak | Ada di skema? | Kolom / catatan |
|---|---|---|
| katalog bahan | ya | `barang(id, nama, jenis, satuan, stock, min_stok)`; `jenis` ≈ kategori |
| toko | ya | `toko(id, nama, jenis, telp, aktif)`; **`telp` tidak diekspor ke DS** |
| bahan ↔ toko | ya | `barang_dan_toko` (tanpa harga, tanpa tanggal, tanpa ketersediaan) |
| permintaan | sebagian | `pesanan(id, id_toko, tanggal DATE, status Menunggu/Selesai)`; terikat ke satu toko, tanpa jam |
| item permintaan | sebagian | `list_barang_pesanan(id_pesanan, id_barang, jumlah)`; tanpa ID item, status, alasan |
| kuantitas diterima | ya | `barang_masuk` + `list_barang_masuk(jumlah)`; bisa menurunkan PENUH/SEBAGIAN |
| harga beli aktual | **tidak** | - |
| harga penawaran + ketersediaan per minggu | **tidak** | - |
| pemakaian bahan | ya (baru) | `barang_digunakan` + `list_barang_digunakan`: dasar FR-09 versi stok bila terisi rutin |

### 5.2 coba-gurat (Prisma, commit `81eae2b` 2026-11-21)

- Harga beli aktual paling dekat dengan `RestockItem.harga` (nullable, per item restock).
- Pergerakan stok ada di `StockMovement` (IN/OUT/RETURN/WASTE/ADJUST) dan `Opname`.
- `PesananItem(pesananId, bahanId, tokoId, jumlah)` tidak menyimpan status, kuantitas dibeli, atau alasan.

### 5.3 AE_deployment (FastAPI, `ai_service/models.py`, commit `f9e71fc` 2026-11-23)

- `SupplierOffer` mewajibkan `price_per_unit_idr ≥ 0` dan `available: bool`. Dampaknya:
  - penawaran dengan harga `null` **harus dihilangkan**, bukan dikirim 0;
  - `available = (ketersediaan_observasi_terakhir == "tersedia")`. Status `terbatas` dan status tidak diketahui hilang informasinya. Usulan jangka menengah: field opsional `availability` enum.
  - Harga `FALLBACK_HISTORIS_*` sebaiknya **tidak** dikirim sebagai `price_per_unit_idr` tanpa penanda. Bila dikirim, `note` perlu menyebut "harga lama".
- `Intent` di AE berisi 4 label (`procurement_request`, `supplier_inquiry`, `urgent_stockout`, `general_faq`). Dataset intent DS berisi 7 label. Pemetaannya perlu disepakati dengan Oktavian.

## 6. Rekomendasi (paling feasible) dan trade-off

**Rekomendasi:** jadikan skema **API-test** (SQLite sekarang, Postgres untuk produksi) sebagai basis. Alasannya:

- Commit-nya paling baru (2026-12-04).
- Sudah ada frontend (React + Vite) dan backend (Node `http` + `node:sqlite`) dalam satu branch. Skema runtime-nya adalah `server/schema.sql` (SQLite). `schema.postgres.sql` adalah padanan untuk produksi dengan 9 tabel yang sama.
- Sudah punya `barang_masuk` dan `barang_digunakan`.

Usulkan **perubahan aditif saja**, tanpa mengubah atau menghapus kolom lama. Usulan di bawah dibahas dan diputuskan oleh Full-stack; DS tidak menjalankan migrasi.

| Opsi | Perubahan | Kelebihan | Kekurangan |
|---|---|---|---|
| A. Turunkan dari skema sekarang | tidak ada | nol perubahan DB | tanpa harga beli → KPI pengeluaran tidak bisa; GAGAL vs belum dibeli tidak bisa dibedakan; tanpa alasan |
| **B. Aditif minimal (disarankan)** | `list_barang_masuk.harga_per_satuan NUMERIC NULL CHECK (>0)`; `list_barang_pesanan` + `id` (surrogate), `status_item`, `alasan_tidak_penuh`; `waktu_permintaan TIMESTAMPTZ` | semua KPI kontrak bisa dihitung; kuantitas dibeli diturunkan dari `list_barang_masuk`; migrasi kecil & mundur-kompatibel | butuh form input harga & status di UI; `pesanan` tetap per toko (permintaan koki yang dibeli di 2 toko = 2 pesanan) |
| C. Tabel baru `permintaan_koki` + `permintaan_item` | tabel terpisah dari `pesanan` | model paling bersih (permintaan ≠ pesanan ke toko) | perubahan terbesar; dekat deadline berisiko |
| D. Tabel `penawaran_toko(id_toko, id_barang, tanggal, harga, ketersediaan)` | tabel baru | `penawaran_terkini` dari data nyata | butuh input mingguan dari staf; bisa ditunda sampai Sultaf memberi data |

Transport yang disarankan adalah endpoint ekspor baca-saja (`GET /api/analitik/item-belanja?sejak=...`) atau ekspor CSV harian dengan kolom sesuai bagian 3. DS tidak membaca DB produksi secara langsung.

## 7. Versi & perubahan

- SemVer. Menambah field opsional dihitung minor. Mengganti nama, menghapus field, atau mengubah arti dihitung **major**.
- Status `PROPOSED` → `ACCEPTED` hanya setelah persetujuan tertulis dari Full-stack dan supervisor.
- Riwayat:
  - 0.1.0: Phase 1, amplop dasar.
  - 0.2.0: Phase 2. Menambah `jenis_data`, `periode.zona_waktu/basis`, `generator`, `penawaran_terkini` dengan `status_harga`, denominator ketersediaan berstatus diketahui, dan arah app → DS.

## 8. Pertanyaan terbuka untuk tim

1. Basis skema MVP: API-test (disarankan) atau coba-gurat Prisma?
2. Apakah Full-stack bersedia menambah harga beli aktual dan status per item (opsi B)?
3. ID untuk AE: string bebas atau kolom `uuid` di app?
4. Siapa yang mengisi harga penawaran mingguan (opsi D), atau cukup memakai harga beli aktual?
5. Pemetaan 7 label intent DS ↔ 4 intent AE.
