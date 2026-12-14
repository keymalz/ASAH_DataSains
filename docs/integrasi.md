# Integrasi DS dengan aplikasi web dan Gen AI

Status 12 Des 2026 (diperbarui setelah integrasi live): **diimplementasi dan dites lokal; ketiga PR sudah di-merge (frontend #5 dan #6 pada 13 Des, Asah_AE#1 pada 14 Des); dashboard Streamlit live; belum diverifikasi di web tim yang di-deploy.**

## Tahap per komponen

Lima tahap dipisah supaya tidak tercampur: **Implementasi** (kode ada), **Dites** (ada bukti uji), **Dipublikasi** (di remote), **Di-merge** (masuk `main` tim), **Deploy** (berjalan di URL).

| Komponen | Implementasi | Dites | Dipublikasi | Di-merge | Deploy |
|---|---|---|---|---|---|
| DS ↔ backend (klien + halaman Data backend) | Ya | Ya: backend `asah_api` 49a68d6 **lokal**, data uji fiktif; sama dengan SQL mandiri | Ya: `keymalz/asah_ds` (privat) | Tidak berlaku (repo DS) | Tidak |
| Tab Prakiraan Belanja di frontend (SQ-14) | Ya | Ya: tsc, build, eslint, uji browser per peran | Ya: PR `Morxidia/asah_frontend#6`, sudah di-merge | Di-merge ke `main` | **Belum diverifikasi** |
| Menu Analitik di frontend | Ya | Ya: tsc, build, eslint, uji browser per peran | Ya: PR `Morxidia/asah_frontend#5`, sudah di-merge | Di-merge ke `main` | **Belum diverifikasi** (butuh `VITE_ANALYTICS_URL` di hosting) |
| Usulan `urgent_stockout` untuk Gen AI | Ya | Ya: kode latih Gen AI asli, jalur sementara | Ya: PR `oktavianprstyd/Asah_AE#1`, di-merge oleh Oktavian 14 Des tanpa review tertulis | Di-merge ke `main` Asah_AE | Tidak berlaku |
| Dashboard DS di Docker | Ya | Ya: 186 tes, uji browser, siklus hidup | Ya (repo) | Tidak berlaku | Ya: https://asahds-tpopynu9jaidu2yvv6x4mb.streamlit.app (publik, simulasi) |

Tidak ada perubahan pada `asah_api` dan tidak ada push ke `main` repo mana pun milik tim.

## Hasil inspeksi

Diperiksa 12 Des 2026 dari repo asli: `Morxidia/asah_api` main 49a68d6, `Morxidia/asah_frontend` main d53d540, `oktavianprstyd/Asah_AE` main 9df1f67
(akses tulis ada pada ketiganya; ketiganya privat; SHA `main` tidak berubah sejak inspeksi pertama). `asah_frontend` adalah repo `asah_kece` yang diganti nama.

| Temuan | Dampak untuk DS |
|---|---|
| Backend Express + Prisma + PostgreSQL, ID integer | Kontrak DS memakai `B001`; dipetakan lewat nama/alias, tanpa fuzzy match |
| Rute: `GET /api/barang`, `/api/pesanan`, `/api/barang-masuk` (juga toko, checklist, kitchen, chat, auth) | DS hanya memakai tiga GET |
| Autentikasi: JWT `Authorization: Bearer` **atau** header `X-API-Key` (satu kunci statis dipetakan ke satu user, `API_KEY_USER_ID`) | DS memakai kunci milik akun berperan LOGISTIK (hanya boleh membaca; `POST /api/barang` ditolak 403, dites) |
| `PesananItem` tidak punya harga maupun urgensi | Urgensi dan harga estimasi tidak tersedia dari API |
| Harga aktual hanya ada di `RestockItem.harga` (`GET /api/barang-masuk`), API mengubah NULL menjadi `0` | Harga `0` = "belum dicatat", bukan Rp0 |
| `barang-masuk` tidak tertaut ke item pesanan di respons (`id_pesanan` null bila tidak diisi) | Persentase pemenuhan (diminta vs dibeli) belum bisa dihitung |
| Tanggal hanya `YYYY-MM-DD`; array lengkap tanpa paginasi | Tidak ada jam permintaan; klien memberi batas baris |
| Peran: KOKI, LOGISTIK, MANAJEMEN; menu diatur `MENU_ROLE` | Menu "Analitik" untuk MANAJEMEN saja |
| Gen AI punya forecast dan model intent sendiri | DS tidak menimpa; hanya menyediakan data, audit, dan usulan |

## Jalur integrasi yang dipakai

1. **Data (live, baca-saja)**: `src/sultaf_ds/api_client.py` mengambil tiga rute dengan kredensial dari environment (`SULTAF_API_URL`, `SULTAF_API_KEY`
   atau `SULTAF_API_TOKEN`; tidak pernah di repo atau image). Fitur: timeout, retry untuk 5xx/jaringan (bukan 401/403/404), validasi skema, batas baris,
   pesan error berbeda untuk konfigurasi, autentikasi, jaringan, dan skema. `src/sultaf_ds/api_adapter.py` memetakan ke tabel DS. Dashboard menampilkan
   halaman **Data backend** hanya bila `SULTAF_API_URL` diisi, lengkap dengan label asal data, waktu pengambilan, dan rekonsiliasi `total_biaya`.
2. **Aturan adapter**: satuan yang tidak bisa dibakukan (pak, atau kg→butir untuk telur) **tidak ditebak**: kuantitas dan harga per satuan baku
   dikosongkan, tetapi uang yang tercatat (jumlah × harga di satuan backend) tetap dihitung karena memang dibayar. Jumlah ≤ 0 ditolak dan dilaporkan.
3. **Bukti live**: `scripts/seed_api_uji.py` mengisi backend lokal lewat operasi API biasa (menolak host non-lokal); `scripts/uji_integrasi_backend.py` membandingkan
   hasil DS dengan SQL mandiri ke Postgres: 7 item, 6 berharga, Rp1.270.000, cocok (`reports/bukti_integrasi_backend/hasil_integrasi.json`). Rincian tangan:
   265.000 + 80.000 + 280.000 + 45.000 + 125.000 + 475.000; daging kambing tanpa harga tidak dihitung sebagai Rp0.
4. **Docker**: container membaca backend host lewat `http://host.docker.internal:<port>` (di dalam container `localhost` adalah container itu sendiri).
5. **Navigasi**: menu "Analitik" untuk MANAJEMEN membuka dashboard di tab baru (`VITE_ANALYTICS_URL`): PR `Morxidia/asah_frontend#5`
   (+33 baris di 5 berkas). Uji browser dengan API lokal: KOKI tidak melihat menu; MANAJEMEN melihat menu, tombol memanggil `window.open(URL, '_blank', 'noopener,noreferrer')`.
   Berkas patch lama tetap ada di `integrasi/patches/` sebagai cadangan.
6. **Kontrol akses**: menu hanya muncul untuk MANAJEMEN dan `App.tsx` memeriksa peran lagi. Itu **belum** melindungi dashboard Streamlit: bila diberi URL publik,
   siapa pun yang tahu alamat bisa membukanya. Data masih simulasi tanpa data pribadi, jadi risikonya rendah; bila data nyata masuk, tempatkan di belakang
   autentikasi atau jaringan privat.
7. **Prediksi**: `estimasi_permintaan_mingguan.json` tampil di halaman Prakiraan sebagai prakiraan **kebutuhan belanja mingguan**, bukan peringatan stok habis.
   Integrasi ke layar monitoring (FR-17) menunggu keputusan tim: tidak ada model ML terpasang dan backend tidak menyimpan riwayat pemakaian/stok yang cukup.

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

Koreksi temuan awal: CSV usulan Gen AI (`docs/intent-labels-oktavian-proposal.csv`) memang 0 contoh `urgent_stockout`, tetapi `tools/train_intent.py` menambah 80 kalimat
dari 8 pola dan melatih 5 kelas (macro F1 0,880 sintetis; recall urgent 0,50, semua salah menjadi `supplier_inquiry`). Split mereka bersih dari kebocoran kerangka
(0 dari 130 kalimat uji, diukur dengan audit DS).

DS menyiapkan **usulan** pelengkap: 60 kalimat tambahan + set tantangan beku 40 kalimat (`outputs/integration/gen_ai/`), divalidasi dengan kode latih Gen AI
tanpa mengubah berkasnya (`reports/validasi_urgent_stockout.json`), dan diajukan sebagai PR berisi file data saja (`oktavianprstyd/Asah_AE#1`).
Tahap: **disiapkan, divalidasi, diusulkan**; belum disepakati, diterima, atau dipakai. Hasil sintetis dan optimistis (recall tantangan 13/24 → 24/24, tetapi pengecoh yang
salah dibaca urgent 1 → 2 dari 16). Model dan arsitektur Gen AI tidak diubah.

## Yang tidak dilakukan

Tidak ada merge, force push, atau push ke `main` repo tim. Tidak ada perubahan pada `asah_api`. Tidak ada koneksi ke basis data produksi: backend uji dijalankan lokal dengan
database terpisah berisi data fiktif. Tidak ada deploy.
