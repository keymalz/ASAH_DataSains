# Integrasi DS dengan aplikasi web dan Gen AI

Status 12 Des 2026: **persiapan selesai, penerapan belum dilakukan.** Repo Full-stack dan Gen AI bukan milik DS; tidak ada perubahan
yang diterapkan ke sana, tidak ada merge, tidak ada deploy.

## Hasil inspeksi

Repo diperiksa read-only dari salinan lokal (`Morxidia/asah_api` commit 49a68d6, `Morxidia/asah_frontend` commit d53d540,
`oktavianprstyd/Asah_AE` commit 9df1f67).

| Temuan | Dampak untuk DS |
|---|---|
| Backend Express + Prisma + PostgreSQL, ID integer | Kontrak DS memakai `B001`; perlu pemetaan nama/kode |
| `PesananItem` tidak punya harga maupun urgensi | Urgensi dan harga estimasi tidak tersedia dari API |
| Harga aktual hanya ada di `RestockItem.harga` (`GET /flow/barang-masuk`), dan API mengubah NULL menjadi `0` | Harga `0` harus dianggap "belum dicatat", bukan Rp0 |
| `barang-masuk` tidak tertaut ke item pesanan (`id_pesanan` selalu `null`) | Persentase pemenuhan (diminta vs dibeli) tidak dapat dihitung |
| Tanggal hanya `YYYY-MM-DD` | Tidak ada jam permintaan |
| Peran: KOKI, LOGISTIK, MANAJEMEN; menu diatur `MENU_ROLE` | Menu "Analitik" cukup ditambahkan untuk MANAJEMEN |
| Gen AI punya forecast dan model intent sendiri | DS tidak menimpa; hanya menyediakan data dan audit |

## Jalur integrasi paling sederhana yang aman

1. **Data**: DS mengambil JSON dari API dengan token **read-only** (disimpan di environment, tidak di repo) lalu memakai
   `src/sultaf_ds/api_adapter.py`. Fungsi di sana murni dan dites dengan fixture sintetis yang berbentuk respons asli
   (`tests/fixtures/api/`). Hanya pengeluaran aktual (dari `barang-masuk`) yang dihitung; angkanya memakai definisi yang sama dengan `kpi.py`
   (dites: `test_ringkasan_sama_dengan_kpi_untuk_data_ekuivalen`).
2. **Navigasi**: menu "Analitik" untuk peran MANAJEMEN membuka dashboard Streamlit di tab baru, alamatnya dari `VITE_ANALYTICS_URL`.
   Patch: `integrasi/patches/frontend-menu-analitik.patch` (4 berkas, +30 baris; lolos `tsc -b`; `git apply --check` bersih terhadap klon baru).
   Terapkan lewat PR tim Full-stack: `git apply --ignore-whitespace integrasi/patches/frontend-menu-analitik.patch`.
3. **Kontrol akses**: menu hanya muncul untuk MANAJEMEN (`MENU_ROLE`), dan `App.tsx` memeriksa peran lagi sebelum menampilkan isinya. Itu
   **belum** melindungi dashboard Streamlit itu sendiri: bila diberi URL publik, siapa pun yang tahu alamat bisa membukanya. Karena data
   masih simulasi dan tanpa data pribadi, risikonya rendah; bila data nyata masuk, tempatkan di belakang autentikasi atau jaringan privat.
4. **Prediksi**: tampilkan `estimasi_permintaan_mingguan.json` lewat halaman Prakiraan. Integrasi ke layar monitoring (FR-17) menunggu
   keputusan tim karena tidak ada model ML terpasang dan stok tidak bisa diprediksi.

## Celah skema (usulan, perlu keputusan tim Full-stack)

Daftar lengkap ada di `api_adapter.GAP_SKEMA`. Ringkas:

| Kebutuhan DS | Ada di API? | Usulan |
|---|---|---|
| Urgensi permintaan | Tidak | Kolom boolean di pesanan atau item |
| Tautan pembelian ke item pesanan | Tidak | `RestockItem.pesananItemId` (nullable) |
| Status pemenuhan per item | Tidak | Turunan dari tautan di atas |
| Harga kosong vs Rp0 | Tidak (NULL → 0) | Kirim `null` |
| Jam permintaan | Tidak | Kirim `createdAt` penuh |
| Kode bahan seperti katalog DS | Tidak | Pemetaan nama atau kolom `kodeBahan` |

## Gen AI

`reports/audit_intent.json` dan `outputs/integration/usulan_pemisahan_intent.csv` adalah masukan untuk Oktavian. Kelas "lapor stok habis"
(`urgent_stockout`) belum punya contoh; DS tidak membuat contoh tanpa pembahasan bersama. Model dan arsitektur Gen AI tidak diubah.

## Yang tidak dilakukan

Tidak ada commit, push, atau PR ke repo `asah_api`, `asah_frontend`, atau `Asah_AE`. Tidak ada koneksi ke basis data produksi.
