# Review DS: perubahan skema aplikasi (8 Des 2026)

Dibaca read-only dari `origin/feature/supabase-auth` (`995a713`) dan `origin/feature/login-ui` (`af676bb`). **Dari pembacaan kode saja; aplikasi tidak dijalankan dan database tidak diakses.**

## Yang berubah sejak 4 Des

- Backend `API-test` kini punya **Prisma + PostgreSQL (Supabase)** dan login JWT. Skema Prisma-nya mirip `coba-gurat`.
- `feature/login-ui`: halaman login/logout, konfigurasi Railway, dan `vercel.json` yang meneruskan `/api/*` ke Railway. Apakah deployment-nya berjalan **belum dicek**.

## Risiko utama: data terbelah di dua database

| Route | Database |
|---|---|
| `auth`, `barang`, `toko` | PostgreSQL (Prisma) |
| `flow` (pesanan, barang masuk, pemakaian), `checklist`, `chat` | SQLite (`node:sqlite`) |

`flow.ts` menyimpan pesanan dan menambah stok di tabel `barang` **SQLite**, sedangkan daftar barang dibaca dari **PostgreSQL**. Perkiraan akibatnya:
- barang yang dibuat lewat `/api/barang` tidak ada di SQLite, sehingga pesanan atau barang masuk untuknya gagal;
- bila ID kebetulan sama, stok bertambah di SQLite dan tidak terlihat di layar;
- jawaban chatbot (SQLite) bisa berbeda dari daftar barang (PostgreSQL).

**Perlu dikonfirmasi dan diuji oleh Full-stack.** DS tidak mengubah kode mereka.

## Dampak ke kontrak data DS (PostgreSQL/Prisma)

| Kebutuhan DS | Di skema baru | Status |
|---|---|---|
| Katalog bahan | `BahanBaku(id, nama, jenis, kategori, ketahanan, satuan, …)` | ada |
| Toko | `Toko(id, nama, alamat, linkToko)` | ada; tidak ada `telp`, jadi kendala seed sebelumnya hilang |
| Harga beli aktual | `RestockItem.harga` (nullable) | **ada** (baru dibanding API-test). Perlu dipastikan: harga per satuan atau total |
| Jumlah dibeli | `RestockItem.jumlah` | ada |
| Item diminta | `PesananItem(id, pesananId, bahanId, tokoId, jumlah)` | ada, dengan ID per item |
| Status per item (penuh/sebagian/gagal) | - | **belum ada** (status hanya di `PesananBelanja`) |
| Alasan tidak terpenuhi | - | **belum ada** |
| Hubungan pembelian ↔ permintaan | `Restock` tidak menunjuk ke pesanan | **belum ada**, jadi tingkat pemenuhan tidak bisa dihitung |
| Pemakaian dan stok | `StockMovement`, `Opname` | ada; bisa jadi dasar forecast stok bila diisi rutin |

**Usulan tambahan minimal (keputusan Full-stack):**
- `RestockItem.pesananItemId Int?`
- `PesananItem.statusItem` dan `PesananItem.alasanTidakPenuh` (nullable)

## Yang jadi usang di paket DS

- `handoff/paket_fullstack/02_usulan_seed_api_test/` disusun untuk skema SQLite lama.
- Bagian skema di `handoff/FULLSTACK_HANDOFF.md` dan `contracts/KONTRAK_DATA_ANALITIK.md` masih merujuk keadaan 4 Des.

Keduanya sebaiknya diperbarui (v0.2) **setelah** Full-stack memastikan skema Prisma adalah basisnya.

## Draf pesan ke Full-stack (belum dikirim)

> Gais, aku baca branch supabase-auth/login-ui. Kayaknya datanya kebelah: `barang`/`toko`/`auth` udah di PostgreSQL, tapi `flow`/`checklist`/`chat` masih SQLite, jadi pesanan & stok bisa nggak nyambung sama daftar barang. Bisa dicek? Terus buat dashboard DS butuh 2 hal kecil: link `RestockItem` → `PesananItem`, dan status per item. Skema Prisma ini fix jadi basis ya? Kalau iya, aku update seed & kontraknya. Detail: `data_science/reports/review_integrasi_skema_2026-12-08.md`.
