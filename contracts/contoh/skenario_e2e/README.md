# Skenario end-to-end: item belanja sampai KPI dashboard

**Data UJI, bukan transaksi Sultaf.** Status pemetaan: **PROPOSED**, belum disepakati Full-stack dan belum diuji ke aplikasi web.

Diuji otomatis di `tests/test_dashboard.py` dan `tests/test_dashboard_app.py`.

## Langkah dan hasil yang harus muncul

Unggah berurutan di tab **Perbarui data** (jenis: Uji / simulasi), lalu pilih sumber **Unggahan: uji/simulasi**.

| Langkah | File | Validasi | Pengeluaran | Item | Cakupan harga | Penuh | Gagal |
|---|---|---|---|---|---|---|---|
| 1 | `01_batch_awal.csv` | 5 sah | Rp350.000 | 5 (1 menunggu) | 66,7% | 50,0% | 25,0% |
| 2 | `02_batch_update.csv` | 1 diperbarui | Rp460.000 | 5 | 75,0% | 60,0% | 20,0% |
| 3 | `03_batch_bermasalah.csv` | 1 sah, 5 ditolak dengan alasan | Rp460.000 | 6 | 75,0% | 60,0% | 20,0% |
| 4 | `01_batch_awal.csv` lagi | sudah pernah diimpor | tidak berubah | 6 | tidak berubah | tidak berubah | tidak berubah |

Persentase penuh dan gagal dihitung dari item **selesai** (PENDING tidak ikut). Cakupan harga = item terbeli berharga / item terbeli.

## Telusur satu transaksi: `REQ-E2E-001-02`

1. **Sumber** (`01_batch_awal.csv`): Kapulaga hijau (B006), diminta 500 g, dibeli 300 g, Rp250/g, toko T14, alasan `stok_toko_terbatas`.
2. **Validasi**: status `TERBELI_SEBAGIAN` sah karena 0 < 300 < 500; total = 300 × 250 = 75.000.
3. **Hitung**: menambah Rp75.000 (bukan 500 × 250); dihitung 1 item terbeli dan berharga; masuk "sebagian", tidak masuk "penuh".
4. **Dashboard**: muncul di tabel "Item belum terpenuhi".

Contoh perubahan: `REQ-E2E-002-01` (beras 2.000 g) berubah dari PENDING menjadi TERBELI_PENUH @Rp55. Pengeluaran naik 2.000 × 55 = Rp110.000. Versi lama disimpan di ledger dengan `aktif = False`.

## Contoh payload satu item (untuk Full-stack)

```json
{
  "request_id": "REQ-E2E-001",
  "request_item_id": "REQ-E2E-001-02",
  "kode_bahan": "B006",
  "satuan": "g",
  "waktu_permintaan": "2026-12-01T07:00:00+07:00",
  "kuantitas_diminta": 500,
  "status_item": "TERBELI_SEBAGIAN",
  "kuantitas_dibeli": 300,
  "harga_beli_aktual_per_satuan": 250,
  "total_biaya_aktual": 75000,
  "kode_toko_aktual": "T14",
  "alasan_tidak_penuh": "stok_toko_terbatas",
  "waktu_pembelian": "2026-12-01T10:30:00+07:00"
}
```

Dashboard saat ini menerima **CSV** dengan kolom tersebut (atau nama internal DS). Belum ada endpoint API atau koneksi database.

Aturan: kosong berarti belum diketahui, bukan 0. Waktu harus WIB (`+07:00` atau tanpa zona); waktu UTC (`Z`) ditolak.

## Usulan pemetaan ke skema Prisma

Dibaca dari `server/prisma/schema.prisma` di `origin/feature/supabase-auth` (`995a713`). Aplikasi tidak dijalankan.

| Field DS | Sumber di Prisma | Status |
|---|---|---|
| `request_id` | `PesananBelanja.id` | ada |
| `request_item_id` | `PesananItem.id` | ada |
| `waktu_permintaan` | `PesananBelanja.tanggal` | ada; konversi ke WIB |
| `kode_bahan` | `PesananItem.bahanId` → `BahanBaku.id` | perlu tabel padanan ID integer ↔ kode `B0xx` |
| `satuan` | `BahanBaku.satuan` | ada; harus sama dengan satuan baku DS |
| `kuantitas_diminta` | `PesananItem.jumlah` | ada |
| `status_item` | - | **belum ada** (`PesananStatus` hanya MENUNGGU/SELESAI per pesanan) |
| `alasan_tidak_penuh` | - | **belum ada** |
| `kuantitas_dibeli` | `RestockItem.jumlah` | ada, tetapi **tidak terhubung** ke `PesananItem` |
| `harga_beli_aktual_per_satuan` | `RestockItem.harga` | **perlu dipastikan**: per satuan atau total |
| `total_biaya_aktual` | turunan dari harga dan jumlah | bergantung jawaban di atas |
| `kode_toko_aktual` | `Restock.tokoId` | ada (`PesananItem.tokoId` adalah toko rencana) |
| `waktu_pembelian` | `Restock.tanggal` | ada; konversi ke WIB |

Catatan: enum `Kategori` di Prisma (PENTING/ON_DEMAND) berbeda arti dengan `kategori` bahan di DS (daging, rempah, dan seterusnya).

## Keputusan yang masih terbuka (Full-stack)

1. Branch dan skema mana yang menjadi basis?
2. Dari mana transaksi belanja diambil: PostgreSQL atau SQLite? Saat ini data terbelah (`reports/review_integrasi_skema_2026-12-08.md`).
3. Bisakah `RestockItem` menunjuk ke `PesananItem`?
4. Bisakah ada status dan alasan per item?
5. `RestockItem.harga` itu harga per satuan atau total?
6. Dashboard di web (F16): ditanam (iframe/tautan ke Streamlit) atau web mengambil JSON dari DS?
