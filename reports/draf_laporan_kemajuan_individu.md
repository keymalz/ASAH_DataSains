# DRAF Laporan Kemajuan Individu: Checkpoint 2

**Identitas**
- Nama: Muhammad Kemal Sabda Majid
- Learning path: Data Science
- Tim: A26-CS130 (Sultaf Restaurant)
- Periode: s.d. 4 Des 2026
- Batas: Formulir Laporan Kemajuan 4–6 Des, logbook Checkpoint 2 pada **6 Des 2026 23.59 WIB** (sumber: Worksheet Capstone)

> **Cara pakai.** Pertanyaan formulir asli belum tersedia, jadi draf ini dibuat per modul.
> - Salin modul yang ditanyakan formulir.
> - Ubah kalimatnya dengan gaya kamu sendiri.
> - Hapus bagian yang belum bisa kamu jelaskan sendiri.
>
> Semua angka diambil dari output pipeline 4 Des 2026. Pekerjaan dibantu asisten AI (Claude Code) dan direview oleh saya. Sebutkan ini bila formulir menanyakan alat yang dipakai.
>
> **Jangan klaim** hal-hal berikut, karena **belum** terjadi:
> - diskusi tim tentang kontrak data;
> - presentasi ke Sultaf;
> - Fariz atau Full-stack sudah memakai data DS.

---

## M1. Pemahaman masalah
- Sumber: wawancara Use Case UMKM 22 Okt 2026.
- Masalahnya, Sultaf mencatat kebutuhan bahan di kertas atau WhatsApp. Pembeli harus berkeliling pasar mencari toko dengan spesifikasi yang tepat, dan menu pernah *sold out* karena bahan terlambat.
- Peran data yang saya rumuskan ada tiga:
  1. katalog bahan yang seragam (nama, alias, spesifikasi, satuan);
  2. direktori supplier beserta riwayat harga dan ketersediaan;
  3. catatan hasil belanja per item, supaya manajemen bisa melihat status pemenuhan dan rekap biaya.
- Tiga pertanyaan bisnis yang saya susun:
  1. Bahan apa yang paling sering tidak terpenuhi penuh?
  2. Kelompok bahan atau toko mana yang menyumbang pengeluaran terbesar?
  3. Bahan apa yang perlu dicek lebih awal atau butuh toko cadangan?

## M2. Penyiapan dataset
- Data primer Sultaf belum tersedia. Karena itu saya memakai workbook **sintetis** (7 sheet) dan membangun **histori belanja simulasi** berseed (181 permintaan, 4.405 item).
- Semua file diberi label sintetis/simulasi.
- Saya juga menyiapkan alur impor untuk data asli Sultaf: batch berversi, impor ulang tidak membuat duplikat, dan data client tidak dicampur dengan data simulasi.

## M3. Audit data
- Saya mengaudit 24.541 baris mentah di 6 sheet. Yang diperiksa: grain, kunci, duplikat, nilai kosong, format harga/tanggal/satuan, dan relasi antartabel.
- Temuan utama:
  - format harga campur (`Rp 55.000`, `55rb`, `55000.00`);
  - empat format tanggal;
  - variasi penulisan satuan;
  - 259 duplikat identik;
  - 104 harga outlier;
  - satuan yang tidak bisa dikonversi tanpa faktor kemasan (kg telur → butir).

## M4. Cleaning & transformasi
- Saya membuat pipeline Python/pandas yang bisa dijalankan ulang dari file mentah, dan file mentah tidak pernah diubah.
- Hasilnya 61 bahan, 20 resep, 211 komposisi, 16 toko, dan 23.108 riwayat penawaran.
- Aturan penting:
  - harga kosong atau 0 dicatat sebagai "tidak diketahui", bukan 0;
  - konversi satuan hanya dilakukan di dalam dimensi yang sama;
  - outlier ditandai, tidak dihapus;
  - 126 baris masuk antrean review manusia.
- Setiap baris mentah punya jejak status, dan jumlahnya cocok: 24.541 = 24.282 dipertahankan + 259 duplikat digabung + 0 dikeluarkan.

## M5. EDA & temuan bisnis (pada data **simulasi**, bukan kondisi Sultaf)
- **Pengeluaran:** total pengeluaran tercatat Rp369,4 juta. Cakupan harganya 90,8%, jadi angka ini adalah batas bawah.
- **Status pemenuhan:** 87,8% item terpenuhi penuh, 7,5% sebagian, 4,7% gagal.
- **Penyebab tidak terpenuhi penuh:** terbanyak karena stok toko terbatas (330 dari 537 item), bukan karena tidak ada toko sama sekali (5 item).
- **Per kategori dan toko:** daging menyumbang 48,5% pengeluaran tercatat, dan Pasar Giwangan 24,8%.
- **Bahan prioritas:** rempah impor (saffron, sumac, loomi, za'atar) hanya tersedia di sedikit toko. Roti pita hanya berstatus terbatas di satu toko, dan air mawar belum punya penawaran.

## M6. Penjaminan kualitas data
- KPI divalidasi dengan hitungan tangan, termasuk kasus tepi: dataset kosong, harga kosong, pembelian sebagian, satuan campur, transaksi ganda, dan denominator nol.
- Saya memperbaiki denominator ketersediaan supplier supaya status yang tidak diketahui tidak ikut dihitung.
- Harga lama yang dipakai sebagai cadangan kini diberi label "harga lama", lengkap dengan tanggal dan umurnya.
- 304 kasus uji Gen AI direkonsiliasi tanpa ada yang dibuang:
  - 272 cocok dan 1 tidak cocok (TC009);
  - 7 cocok dan 1 tidak bisa diverifikasi (TC027);
  - 23 konsisten.

## M7. Validasi & reprodusibilitas
- **Tes:** 71 tes otomatis lulus (24 tes Phase 1, 44 tes Phase 2, 3 tes Phase 3).
- **Determinisme:** pipeline dijalankan ulang dari checkout bersih dan hasilnya identik.
- **Outlier:** detektor diuji ulang secara independen di data baru. Anomali ≥2,5x tertangkap 100% dengan alarm palsu 0,02%. Kenaikan halus 1,5x tidak tertangkap, dan ini saya laporkan sebagai batas detektor. Hasil 104/104 sebelumnya ternyata in-sample.
- **Kebocoran data FR-09:** split berbasis waktu, fitur hanya dari minggu sebelumnya, dan minggu yang tidak lengkap dikeluarkan. Kebocoran kecil dari Phase 1 (3 dari 2.809 nilai) sudah diperbaiki.
- **Versi:** library dikunci di `requirements-lock.txt`.

## M8. Kesiapan kolaborasi (siap diserahkan, **belum** diserahkan)
- **Kontrak data** v0.2.0 berstatus **PROPOSED**, belum disepakati tim.
- **Paket handoff** sudah siap untuk tiga pihak:
  - Full-stack: field database yang dibutuhkan, contoh JSON, KPI, dan kriteria penerimaan.
  - Fariz: dataset FR-09, allowlist fitur dengan pengaman, split, dan baseline.
  - Oktavian: katalog, resep, usulan pemetaan 7→4 intent, serta TC009/TC027.
- Status: READY FOR HANDOFF, belum HANDOFF COMPLETED.

## M9. Kendala
- Data primer Sultaf belum diterima, jadi semua angka masih sintetis/simulasi.
- Tim belum menyepakati basis skema dan tipe ID. App memakai integer, Gen AI memakai UUID, dan app live di Vercel masih frontend saja.
- Scope model berbeda antardokumen: di Checklist ia Side Quest, di SRS ia Must, dan Use Case menaruh forecasting di luar scope.

## M10. Rencana berikutnya
1. Membahas kontrak PROPOSED dengan Full-stack dan pemetaan intent dengan Oktavian.
2. Menyepakati pembagian eksperimen FR-09 dengan Fariz.
3. Meminta data minimum ke Sultaf, dimulai dari konversi kemasan telur/roti pita dan catatan belanja 4–8 minggu.

## M11. Bukti
Branch `ds/kemal-data-audit`, folder `data_science/`. Tautan GitHub (repo private tim): https://github.com/Morxidia/asah_kece/tree/ds/kemal-data-audit/data_science

- Ringkasan dan status: `PROJECT_STATE.md`, `reports/main_quest_bukti.md`
- Hasil tes dan QA: `reports/hasil_tes_phase2.txt`, `reports/qa_report.md`
- Rekonsiliasi: `reports/rekonsiliasi_baris.csv`, `reports/rekonsiliasi_kasus_uji.csv`
- Validasi dan kebocoran: `reports/validasi_independen_outlier.csv`, `reports/audit_kebocoran_fr09.csv`
- Analisis: `notebooks/01_audit_cleaning_eda.ipynb`
- Kontrak dan handoff: `contracts/`, `handoff/`

---

## Versi ringkas untuk logbook (± 120 kata)

Minggu ini saya menyelesaikan audit dan pipeline cleaning data pengadaan Sultaf, dari file mentah sintetis hingga tabel bersih. Setiap baris mentah punya jejak dan jumlahnya cocok (24.541 baris). Saya membuat histori belanja simulasi dan menjawab 3 pertanyaan bisnis di notebook EDA. Saya memvalidasi KPI dengan hitungan tangan dan menguji ulang detektor outlier secara independen. Saya juga mengaudit kebocoran data pada dataset FR-09. Hasilnya 71 tes otomatis lulus, dan pipeline bisa dijalankan ulang dengan hasil identik. Untuk kolaborasi, saya menyiapkan usulan kontrak data (status PROPOSED) dan paket handoff untuk Full-stack, Fariz, dan Oktavian. Paket ini belum dibahas dengan tim. Kendala utama: data primer Sultaf belum ada, dan tim belum menyepakati skema database serta tipe ID. Bukti: https://github.com/Morxidia/asah_kece/tree/ds/kemal-data-audit/data_science
