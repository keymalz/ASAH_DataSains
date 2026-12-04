# KEMAL_DS_BRIEFING: panduan memahami & mempertahankan pekerjaan DS Sultaf

Angka di dokumen ini diambil dari output pipeline 4 Des 2026. Semuanya berasal dari data **sintetis/simulasi**.

Bila angka berubah setelah pipeline dijalankan ulang, rujuk ke sumber aslinya:
- `reports/qa_summary.json`
- `outputs/integration/*.json`

---

## 1. Masalah bisnis Sultaf

Sultaf adalah restoran Timur Tengah di Yogyakarta. Dari wawancara 22 Okt 2026, alur belanjanya begini:

1. Koki mencatat kebutuhan bahan di kertas atau WhatsApp.
2. Pembeli berkeliling pasar mencari toko yang punya bahan dengan spesifikasi yang tepat.
3. Bila bahan tidak didapat atau terlambat, menu bisa **sold out** (pernah terjadi pada Nasi Mandhi).

Akibatnya manajemen tidak punya catatan rapi tentang:
- apa yang diminta dan apa yang berhasil dibeli;
- berapa biayanya;
- toko mana yang bisa diandalkan.

**Peran DS:**
1. Menyiapkan data yang bersih: katalog bahan, resep, dan direktori toko.
2. Mendefinisikan metrik yang jujur: pengeluaran, pemenuhan, dan ketersediaan.
3. Memberi daftar prioritas bahan yang perlu dicek lebih awal.

## 2. Kenapa memakai data sintetis?

Sultaf belum memberi data asli (nota, catatan belanja, toko langganan). Tanpa data, pipeline dan dashboard tidak bisa dibangun dan dites. Karena itu kita memakai:

- **Workbook sintetis.** Isinya katalog, resep, dan 53 minggu penawaran dari 16 toko. Nama dan alamat toko berasal dari sumber publik, tetapi harga dan stoknya buatan.
- **Histori belanja simulasi.** Simulator berseed 20261204 membuat 181 permintaan berisi 4.405 item.

**Konsekuensinya:** hasil analisis membuktikan bahwa *cara* menghitungnya benar, tetapi tidak menggambarkan kondisi Sultaf. Karena itu setiap output diberi label `is_simulasi`, `label_data`, dan `sumber_data`. Bila data Sultaf datang, data itu diimpor terpisah dan tidak dicampur dengan data simulasi.

## 3. Struktur & hubungan tabel

```
katalog_bahan (id_bahan) ──< komposisi_resep >── resep_standar (recipe_id)
      │
      └──< riwayat_penawaran >── toko (id_toko)          [1 baris = toko × bahan × minggu]
              └─► penawaran_terkini                      [1 baris = toko × bahan, observasi terakhir]
      └──< histori_belanja_simulasi                      [1 baris = 1 item permintaan]
```

**Grain** artinya "satu baris = apa". Contohnya `riwayat_penawaran`: satu baris adalah penawaran satu toko untuk satu bahan pada satu minggu. `id_toko` yang muncul berulang **bukan duplikat**, karena itu memang riwayat mingguannya.

## 4. Apa yang dilakukan pipeline cleaning

`python run_pipeline.py` menjalankan 8 langkah. Yang terpenting:

1. **Membaca file mentah tanpa mengubahnya.** Hash sha256 file dicek di tes untuk memastikan ini.
2. **Menyeragamkan format.**
   - Harga: `Rp 55.000`, `55rb`, dan `55000.00` semuanya menjadi 55000. Harga kosong, `-`, atau `0` dicatat sebagai **tidak diketahui**, bukan 0.
   - Tanggal: ada 4 format campuran. Format angka dibaca hari-bulan-tahun. Ini terbukti benar karena 100% tanggal jatuh di hari Senin, dan bacaan alternatif bulan-hari tidak pernah jatuh di kalender penawaran.
   - Satuan: g, gr, gram, kg, ons, dan lainnya disamakan. Konversi **hanya** dilakukan di dalam dimensi yang sama. kg telur → butir **tidak** ditebak.
3. **Menggabungkan duplikat identik** (259 baris), sementara riwayat dengan tanggal berbeda tetap disimpan.
4. **Menandai harga outlier** (104) tanpa menghapusnya.
5. **Mencatat jejak setiap baris.** 24.541 baris mentah = 24.282 dipertahankan + 259 digabung + 0 dikeluarkan. Bila jumlahnya tidak cocok, pipeline berhenti.
6. **Menambah atribut dari `config/`** (kategori bahan dan alamat toko). Atribut ini diekstrak dari workbook v1 dan asal-usulnya tercatat.

## 5. Tiga pertanyaan bisnis & hasilnya (simulasi)

| Pertanyaan | Hasil | Interpretasi |
|---|---|---|
| 1. Bahan apa yang paling sering tidak terpenuhi penuh? | Cabai bubuk, kacang arab, paprika bubuk, pala biji, bumbu baharat (sekitar 20–27% item tidak penuh). Penyebab terbanyak: stok toko terbatas (330 dari 537 item tidak penuh). Hanya 5 item gagal karena tidak ada toko sama sekali | Urutan belum stabil karena jumlah item per bahan kecil (22–107) |
| 2. Pengeluaran terbesar di kategori/toko mana? | Daging 48,5% dari pengeluaran tercatat; toko terbesar Pasar Giwangan 24,8% | Wajar karena daging mahal. Kategori roti tidak punya harga tercatat sama sekali, jadi tampil kosong, bukan Rp0 |
| 3. Bahan apa yang perlu dicek lebih awal atau butuh toko cadangan? | Saffron, sumac, loomi, za'atar (rempah impor, sedikit toko), roti pita (hanya "terbatas" di 1 toko), air mawar (belum ada penawaran) | Cocok dijadikan label "cek lebih awal / siapkan toko cadangan" di dashboard |

**Ringkasan keseluruhan:**
- Total pengeluaran tercatat **Rp369.397.389**, dengan cakupan harga 90,8%.
- Status item: 87,8% terpenuhi penuh, 7,5% sebagian, 4,7% gagal.
- Ada 18 item yang masih pending.

## 6. Arti setiap KPI

| KPI | Arti | Jebakan yang dihindari |
|---|---|---|
| Total pengeluaran tercatat | Jumlah biaya item yang dibeli **dan** harganya dicatat | Item tanpa harga tidak dihitung Rp0. Angka ini adalah **batas bawah** |
| Cakupan harga | Persentase item terbeli yang harganya tercatat | Wajib ditampilkan di samping total Rp |
| % penuh / sebagian / gagal | Dibagi dengan "item selesai" (PENUH + SEBAGIAN + GAGAL) | PENDING tidak dihitung, karena hasilnya belum diketahui |
| % kuantitas terpenuhi | Jumlah dibeli / jumlah diminta, **per bahan** | Gram tidak boleh dijumlah dengan butir |
| % observasi habis/terbatas | Dibagi hanya dengan observasi yang **statusnya diketahui** | Status kosong bukan berarti "tersedia". Phase 1 salah di sini: contoh uji menghasilkan 33,3%, padahal seharusnya 50% |
| Toko tersedia minggu terakhir | Jumlah toko berstatus "tersedia" di minggu penawaran terakhir | Disertai jumlah toko yang statusnya tidak diketahui |

## 7. Temporal data leakage (kebocoran data waktu)

**Kebocoran** terjadi bila model saat dilatih "melihat" informasi yang tidak akan tersedia saat prediksi sungguhan. Contohnya memakai data minggu depan untuk memprediksi minggu ini. Akibatnya skor model terlihat bagus di laporan, tetapi jelek di dunia nyata.

Yang kita lakukan untuk mencegahnya:
- **Split berdasarkan waktu**, tidak diacak. Train sampai 7 Sep 2026, test 14 Sep–23 Nov 2026.
- **Fitur hanya dari minggu sebelumnya** (lag, rata-rata 4 minggu, harga minggu lalu).
- **Bug Phase 1 diperbaiki.** Flag outlier harga dulu menghitung median ±3 minggu, termasuk 3 minggu ke depan. Efeknya kecil (3 dari 2.809 nilai), dan sekarang diganti versi **kausal** yang hanya melihat ke belakang.
- **Kolom `info_n_item_minggu_target`** dihitung dari minggu target itu sendiri, jadi ditandai bukan fitur dan diblokir oleh loader.
- **Minggu terakhir** hanya berisi 1 hari data, jadi dikeluarkan dari train/test.

## 8. Kenapa harga penawaran bukan pengeluaran aktual

- **Harga penawaran** = harga yang *ditawarkan* toko minggu itu.
- **Pengeluaran** = uang yang *benar-benar dibayar*.

Keduanya bisa berbeda karena tawar-menawar, jumlah yang dibeli tidak sama dengan yang diminta, toko lain yang akhirnya dipakai, atau barang yang tidak jadi dibeli. Karena itu pengeluaran hanya dihitung dari `harga_aktual_per_satuan` di catatan belanja.

Bila harga penawaran terbaru rusak (outlier atau kosong), kita memakai harga valid sebelumnya. Harga itu diberi label "FALLBACK_HISTORIS" beserta tanggal dan umurnya, karena harga lama tidak membuktikan barangnya masih ada hari ini.

## 9. Kenapa belum bisa memprediksi stockout aktual

Untuk memprediksi "kapan stok habis", kita perlu:
- stok awal;
- pemakaian harian;
- barang masuk;
- barang terbuang.

Workbook tidak punya satu pun dari data itu. Yang bisa kita lakukan sekarang adalah memperkirakan **jumlah permintaan belanja mingguan**. Ini berbeda dari stok, karena koki bisa meminta lebih atau kurang dari yang dipakai. Itu pun masih di atas data simulasi, sehingga model hanya akan mempelajari aturan simulator.

Branch app `API-test` sekarang punya tabel `barang_digunakan`. Bila tabel itu diisi rutin, prediksi stok bisa dinilai ulang.

## 10. Bagaimana manajemen restoran akan memakai hasil DS

- **Kartu rekap biaya:** "Rp… tercatat (harga tercatat untuk X dari Y item)".
- **Daftar item yang kurang atau gagal** dalam 14 hari terakhir. Gunanya untuk follow-up pembelian.
- **Label "cek lebih awal / siapkan toko cadangan"** per bahan, beserta alasan dalam kalimat biasa.
- **Harga dan stok terakhir per toko**, dengan tanda "harga lama" bila perlu.

Semua ini baru akan bermakna setelah app mencatat transaksi asli. Kontrak datanya masih **PROPOSED**.

## 11. Keterbatasan

1. Semua data sintetis/simulasi. Target 40% hemat waktu dan 0% sold out **belum bisa dibuktikan**.
2. Detektor outlier (ambang ×2 / ×0,4) tidak menangkap kenaikan halus seperti ×1,5. Hasil 104/104 terhadap label v1 adalah in-sample.
3. Konversi telur kg→butir dan roti pita pak→lembar tidak dilakukan sampai ada faktor bersumber.
4. Kategori bahan dan alamat toko berasal dari workbook v1 dan belum dicek di lapangan.
5. Pembagian kerja dengan tim belum disepakati. Kontrak dan handoff masih berstatus "siap diserahkan".

---

## 12. Sepuluh pertanyaan mentor/asesor & jawaban latihan

**1. "Kenapa tidak pakai data asli Sultaf?"**
Data asli belum diberikan. Supaya pengembangan tidak terhenti, kami memakai data sintetis yang diberi label jelas di setiap file, dan menyiapkan alur impor data asli. Angka analisis kami sebut "skenario simulasi", bukan kondisi Sultaf.

**2. "Bagaimana kamu tahu cleaning-nya benar?"**
Ada empat bukti:
- (a) Jumlah baris direkonsiliasi: setiap baris mentah punya status, dan totalnya cocok (24.541).
- (b) Hasilnya dibandingkan dengan workbook referensi v1.
- (c) 71 tes otomatis, termasuk tes parsing harga, tanggal, dan satuan.
- (d) Pipeline dijalankan ulang dari checkout bersih dan hasilnya identik.

**3. "Kenapa harga kosong tidak diisi 0 atau rata-rata?"**
Nol berarti gratis, dan itu salah. Rata-rata berarti mengarang nilai. Harga kosong dicatat "tidak diketahui", dan KPI menampilkan cakupan harga supaya pembaca tahu seberapa lengkap angkanya.

**4. "Deteksi outlier kamu 104/104, bagus sekali?"**
Itu in-sample, karena aturannya disesuaikan sambil melihat label v1. Pada uji independen dengan data baru, anomali besar (≥2,5x) tertangkap 100% dengan alarm palsu 0,02%. Tetapi kenaikan ×1,5 sama sekali tidak tertangkap. Ini batas yang saya laporkan.

**5. "Apa itu data leakage, dan apakah datasetmu bebas leakage?"**
Leakage adalah informasi masa depan yang masuk ke fitur. Dataset FR-09 memakai split waktu dan fitur dari minggu sebelumnya saja. Audit menghitung ulang 300 sampel dari data masa lalu dan hasilnya 300 sama. Ada juga tes yang mengubah data masa depan, dan fitur masa lalu tidak berubah. Bocor kecil dari Phase 1 (3 nilai) sudah diperbaiki.

**6. "Kenapa MAE dipisah per satuan?"**
Kesalahan 100 gram dan kesalahan 100 butir tidak sebanding. Menggabungkannya menghasilkan angka tanpa makna.

**7. "Apa bedanya harga penawaran dan pengeluaran?"**
Penawaran adalah harga yang diminta toko, sedangkan pengeluaran adalah uang yang benar-benar dibayar. Pengeluaran hanya dihitung dari harga beli aktual.

**8. "Kenapa tidak memprediksi kapan stok habis?"**
Tidak ada data stok, pemakaian, maupun barang masuk. Yang bisa dilakukan adalah estimasi permintaan mingguan, dan itu pun masih di data simulasi.

**9. "Kenapa telur per kg tidak diubah ke per butir?"**
Konversinya butuh berat per butir, dan berat itu berbeda-beda. Menebak 16 butir/kg ditolak supervisor. Harga per kg tetap disimpan, harga per butir dibiarkan kosong, dan kasus uji yang bergantung padanya ditandai "tidak bisa diverifikasi".

**10. "Apa kontribusimu ke tim dan apa yang belum selesai?"**
Saya menyiapkan data bersih, KPI tervalidasi, dataset FR-09, usulan kontrak data, dan paket handoff untuk semua jalur. Yang belum selesai:
- kontrak belum disepakati;
- data belum dipakai di app;
- data asli Sultaf belum ada.

Saya tidak mengklaim hal-hal itu sudah selesai.
