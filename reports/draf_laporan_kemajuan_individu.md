# DRAF Laporan Kemajuan Individu: Checkpoint 2 (untuk direview Kemal sebelum dikirim)

Nama: Muhammad Kemal Sabda Majid · Learning path: Data Science · Tim A26-CS130 (Sultaf Restaurant)
Periode laporan: s.d. 4 Des 2026 · Batas Checkpoint 2: 6 Des 2026 23.59 WIB

> Draf ini hanya memuat pekerjaan yang ada buktinya di branch lokal `ds/kemal-data-audit`.
> Pekerjaan dibantu asisten AI (Claude Code) dan direview oleh saya. Sesuaikan kalimatnya dengan cara kamu menjelaskan,
> lalu hapus bagian yang tidak kamu kerjakan atau belum kamu pahami.

## Pekerjaan yang sudah dikerjakan

### Phase 1 (pipeline & analisis)

1. **Audit dataset sintetis.** Audit mencakup 7 sheet dan 23.339 baris penawaran mentah: grain, kunci, duplikat, nilai kosong, format harga/tanggal/satuan, dan relasi.
2. **Pipeline cleaning yang bisa dijalankan ulang** dari file mentah. Hasilnya 61 bahan, 20 resep, 211 komposisi, 16 toko, dan 23.108 riwayat penawaran. Selain itu ada 126 baris antrean review, termasuk 104 harga outlier dan konversi kg telur → butir yang sengaja tidak ditebak.
3. **Histori belanja simulasi** berseed: 181 permintaan, 4.405 item, berlabel simulasi.
4. **Notebook EDA** yang menjawab 3 pertanyaan bisnis.
5. **Output JSON/CSV** untuk dashboard, **kamus data**, **dataset FR-09**, dan **alur impor data Sultaf**.

### Phase 2 (validasi & hardening, 4 Des)

6. **Rekonsiliasi baris.** Setiap baris mentah kini punya status: dipertahankan, duplikat digabung, atau dikeluarkan beserta alasannya. Totalnya cocok di 6 sheet (24.541 = 24.282 + 259 + 0), dan pipeline berhenti bila tidak cocok.
7. **Memisahkan enrichment dari cleaning.**
   - Kategori bahan dan atribut toko dari workbook v1 dipindah ke `config/`.
   - Asal-usulnya dicatat dengan hash di `PROVENANCE.json`, dan ada skrip untuk membuat ulang file tersebut.
   - Pipeline bisa jalan tanpa file itu (`--tanpa-enrichment`).
8. **Harga fallback diberi label jujur.**
   - Bila harga terakhir outlier atau kosong, pipeline memakai harga valid sebelumnya dan menandainya `FALLBACK_HISTORIS_*` beserta tanggal dan umurnya (31 dari 436 pasangan toko-bahan).
   - Ketersediaan stok hanya diambil dari observasi terakhir.
9. **Evaluasi independen detektor outlier.** Hasil 104/104 terhadap label v1 ternyata in-sample. Saya mengujinya ulang pada data sintetis baru dengan anomali suntikan:
   - anomali ≥2,5x tertangkap 100%, dengan alarm palsu 0,02%;
   - kenaikan halus 1,5x tidak tertangkap, dan ini dilaporkan sebagai batas detektor.
10. **Audit kebocoran FR-09.**
    - Fitur harga Phase 1 memakai flag outlier yang melihat 3 minggu ke depan. Efeknya kecil (3 dari 2.809 nilai), lalu diganti versi kausal.
    - Minggu terakhir yang hanya berisi 1 hari dikeluarkan dari train/test.
    - Kolom dari minggu target ditandai sebagai bukan fitur.
11. **Rekonsiliasi 304 kasus uji Gen AI** tanpa membuang kasus gagal. Hasilnya 272 cocok + 1 tidak cocok (TC009), 7 cocok + 1 tidak bisa diverifikasi (TC027, butuh konversi telur yang ditolak), dan 23 konsisten.
12. **KPI diperketat.**
    - Validasi input menolak transaksi ganda, harga 0, satuan campur, dan status yang tidak konsisten.
    - Denominator ketersediaan supplier sekarang hanya status yang diketahui. Contoh uji: dari 33,3% menjadi 50,0%.
13. **Tes:** 68 tes otomatis lulus (24 lama + 44 baru). Pipeline yang dijalankan 3x menghasilkan output identik.
14. **Usulan kontrak data** (`contracts/KONTRAK_DATA_ANALITIK.md`, status PROPOSED). Isinya ID kanonik, definisi status item, harga beli vs harga penawaran, aturan null, contoh JSON, dan pemetaan ke 3 skema branch tim. Tidak ada kode tim lain yang diubah.

## Bukti

Semua di folder `data_science/`, branch lokal `ds/kemal-data-audit` (tautan GitHub menyusul setelah PR disetujui):

- `reports/main_quest_bukti.md`
- `reports/hasil_tes_phase2.txt`
- `reports/qa_report.md`
- `reports/rekonsiliasi_baris.csv`
- `reports/validasi_independen_outlier.csv`
- `reports/audit_kebocoran_fr09.csv`
- `contracts/`
- `notebooks/01_audit_cleaning_eda.ipynb`

## Kendala

- Data primer Sultaf belum diterima (catatan belanja, toko langganan, konversi kemasan), sehingga semua angka masih sintetis/simulasi.
- Kontrak data belum disepakati tim. Tiga branch memakai skema dan tipe ID berbeda: integer di app, UUID di AE.
- Scope model berbeda antardokumen: di Checklist ia Side Quest, di SRS ia Must, dan Use Case menaruh forecasting di luar scope.

## Rencana berikutnya (menunggu review supervisor)

1. Membahas kontrak data PROPOSED dengan Full-stack dan Gen AI.
2. Menyerahkan dataset FR-09 dan spesifikasinya ke Fariz.
3. Meminta data minimum ke Sultaf dan mengimpornya bila tersedia.
