# Kontribusi Data Science untuk Project Brief (bahan tempel)

Draf untuk disalin ke templat Project Brief tim (batas pengumpulan 20 Des 2026). Bukan dokumen final: tim yang menyatukan dan
mengisi bagian Full-stack dan Gen AI. Semua angka berasal dari data **sintetis/simulasi**.

## Untuk "Ringkasan Hasil" (bagian DS, di bawah 250 kata bila digabung)

**Terbukti (pada data simulasi).** Repo Data Science berisi pipeline pembersihan data yang dapat diulang dan dites (186 tes lolos, lokal dan di CI GitHub), dijalankan di Docker dan dites di browser,
dashboard Streamlit enam halaman dengan filter yang konsisten, unggah CSV yang diperbarui dalam sekitar 0,23 detik, dan evaluasi
prakiraan kebutuhan mingguan. Rata-rata 4 minggu mengalahkan Linear Regression dan Decision Tree pada validasi, sehingga tidak ada
model ML yang dipasang. Audit data intent menemukan bahwa pemisahan acak membocorkan 12,2% kalimat uji. Dashboard membaca data dari backend aplikasi (diuji pada backend lokal berisi data uji fiktif: hasil sama dengan hitungan SQL mandiri).

**Belum terbukti / harapan.** Manfaat bagi Sultaf (hemat waktu belanja, berkurangnya bahan habis) belum bisa diukur karena belum ada data
transaksi nyata. Menu Analitik dan tab Prakiraan Belanja di aplikasi web sudah dibuat, dites, dan di-merge ke `main` frontend oleh Full-stack (belum diverifikasi di web yang di-deploy); dashboard sudah live di https://asahds-tpopynu9jaidu2yvv6x4mb.streamlit.app (mode publik, data simulasi).

## Untuk "Status Akhir vs Project Plan" (Bagian 3)

| Fitur / hasil kerja | Target awal / indikator selesai | Status dan bukti | Perubahan / kendala |
|---|---|---|---|
| Model prediksi FR-09 | Minimal 2 model (LR vs DT), MAE/RMSE pada test 20%, alasan pemilihan di README | **Selesai** (data simulasi). `reports/forecast/`, README bagian 13 | Target diubah menjadi kuantitas permintaan belanja karena data stok/pemakaian tidak ada. Tidak ada model ML terpasang karena baseline menang di validasi |
| Dashboard DS FR-16 | Filter periode, indikator pengeluaran, rekomendasi stok; tertaut di dashboard monitoring | **Sebagian Selesai**. Dashboard lokal dan Docker: `reports/bukti_uji_browser/`, `reports/bukti_uji_container/`; tautan di web: PR `Morxidia/asah_frontend#5` | Dashboard live: https://asahds-tpopynu9jaidu2yvv6x4mb.streamlit.app (publik, simulasi). PR #5 sudah di-merge (13 Des); belum diverifikasi di web yang di-deploy |
| Unggah CSV FR-18 | Grafik terbarui ≤ 5 detik | **Selesai**. Uji browser ~0,23 detik | Hanya pada dashboard lokal |
| Prediksi di web app FR-17 | Rekomendasi stok tampil di dashboard monitoring | **Belum Selesai**. Keluaran siap: `outputs/integration/estimasi_permintaan_mingguan.json` | Butuh integrasi Full-stack; "stok hampir habis" tak bisa dihitung tanpa data stok |
| Kamus data FR-12 | Kamus data lengkap | **Selesai**. `reports/data_dictionary.md` | - |
| Data intent untuk Gen AI FR-14 | ≥ 4 intent, set uji berlabel | **Sebagian Selesai**. `reports/audit_intent.json` | Kelas "lapor stok habis" 0 contoh; akurasi model milik Gen AI |

## Untuk "Checklist Teknis dan Bukti" (Bagian 4)

Baris Data Science. Status mengikuti [`asah_checklist.md`](asah_checklist.md) (19 Terpenuhi, 2 Sebagian, 0 Belum Terpenuhi dari 21; Main Quest 7/7, Side Quest 12/14).

| LP / jenis quest | List Tech Stack | Status | Lokasi bukti |
|---|---|---|---|
| Data Science / Main Quest | Identifikasi masalah dan peran data (F3) | Terpenuhi, berdasarkan dokumen tim (Interview dan Use Case, Project Plan, SRS). Persetujuan tertulis atas rumusan DS belum ada | README bagian 3, `docs/asah_checklist.md` |
| Data Science / Main Quest | Pertanyaan bisnis (F4) | Terpenuhi | `src/sultaf_ds/insight.py`, README bagian 3 |
| Data Science / Main Quest | Data wrangling (F5) | Terpenuhi | `reports/qa_report.md`, `data/review/lineage_baris_mentah.csv` |
| Data Science / Main Quest | Analisis dan penjelasan (F6) | Terpenuhi | Halaman Analitik Bahan/Supplier, notebook |
| Data Science / Main Quest | Penyajian temuan dan rekomendasi (F7) | Terpenuhi | Blok insight di dashboard |
| Data Science / Main Quest | Data untuk tim lain + cara pakai (F8) | Terpenuhi | `outputs/integration/`, `contracts/`, `handoff/` |
| Data Science / Main Quest | Verifikasi data dan hasil (F9) | Terpenuhi | `reports/perbandingan_v1.csv`, `tests/test_kpi_edge.py` |
| Data Science / Side Quest | Dashboard Streamlit, indikator, filter, pembaruan data (F12-F14) | Terpenuhi | `reports/bukti_uji_browser/hasil.json` |
| Data Science / Side Quest | Data primer atau dummy berlabel (F15) | Terpenuhi lewat jalur dummy berlabel yang diizinkan teks resmi; data primer transaksi belum diterima dan bukti permintaan data belum ada | README bagian 2 |
| Data Science / Side Quest | Integrasi dashboard ke web (F16) | Sebagian. Diimplementasi, dites, dan di-merge (13 Des); belum diverifikasi di web yang di-deploy | PR `Morxidia/asah_frontend#5` |
| Data Science / Side Quest | Format data dengan Gen AI (F18) | Terpenuhi, dengan catatan: usulan data disiapkan, divalidasi, dan di-merge oleh pemilik repo Gen AI (Oktavian, 14 Des); tidak ada review atau konfirmasi tertulis | `reports/audit_intent.json`, PR `oktavianprstyd/Asah_AE#1` |
| Data Science / Side Quest | Feature engineering, kamus data, split tanpa kebocoran (F19-F21) | Terpenuhi | `reports/audit_kebocoran_fr09.csv`, `reports/data_dictionary.md` |
| Data Science / Side Quest | Model, uji fitur, uji held-out, perbandingan (F23-F26) | Terpenuhi | `reports/forecast/`, `reports/f24/` |
| Data Science / Side Quest | Integrasi prediksi ke web (F27) | Sebagian. Tab Prakiraan Belanja diimplementasi, dites, dan di-merge (13 Des); belum diverifikasi di web yang di-deploy; estimasi kebutuhan belanja, bukan prediksi stok dan bukan model ML | PR `Morxidia/asah_frontend#6`, `outputs/integration/estimasi_permintaan_mingguan.json` |

## Untuk "Ringkasan Pengujian dan Evaluasi" (Bagian 5)

| Alur / aspek diuji | Skenario dan hasil diharapkan | Hasil aktual / bukti | Kendala / tindak lanjut |
|---|---|---|---|
| Unggah CSV end-to-end | Unggah batch 1, terapkan: total Rp350.000; unggah batch 2: Rp460.000 | Lulus di Microsoft Edge 158: Rp350.000 → Rp460.000, ~0,23 detik. `reports/bukti_uji_browser/hasil.json` | Awalnya pilihan formulir hilang saat pindah halaman; diperbaiki dengan menyimpan nilai di sesi, uji ulang lulus |
| Impor ulang berkas sama | Total tidak berubah | Lulus: tetap Rp460.000, pesan "sudah pernah diimpor" | Tidak ada |
| Input salah | Batch dengan 5 baris bermasalah ditolak dengan alasan | Lulus: 5 baris ditolak, alasan tampil | Tidak ada |
| Data kosong akibat filter | Tampil keadaan kosong, bukan error | Lulus (`09_filter_kosong.png`) | Tidak ada |
| Tampilan 1440 / 768 / 390 px | 6 halaman tanpa pengecualian dan tanpa overflow horizontal | Lulus 18 kombinasi | Tabel "Bahan prioritas" panjang di 390 px; masih bisa dipakai |
| Angka KPI | Sama dengan hitung tangan | Lulus (`tests/test_kpi_edge.py`, Rp350.000, 66,7%, 50,0%, 25,0%) | Tidak ada |
| Keandalan hasil | Pipeline diulang menghasilkan keluaran sama | Lulus; hanya stempel waktu berubah | Tidak ada |

## Untuk "Evaluasi AI" (bagian DS)

Tim membandingkan Linear Regression, Decision Tree (dituning), dan dua baseline (sama dengan minggu lalu, rata-rata 4 minggu) untuk
memperkirakan kuantitas permintaan belanja mingguan tiap bahan. Pembagian data kronologis (583 baris test tidak dipakai untuk memilih).
Pada tiga jendela validasi di dalam data latih, median MAE relatif adalah 0,725 untuk rata-rata 4 minggu, 0,760 Decision Tree,
0,777 Linear Regression, dan 0,964 untuk "sama dengan minggu lalu". Tim memilih rata-rata 4 minggu dan **tidak memasang model ML**.
Di test per satuan, MAE gram: 1.092,7 (rata-rata 4 minggu), 1.096,4 (LR), 1.079,3 (DT); Linear Regression jauh lebih buruk pada satuan
hitung (butir, lembar). Keterbatasan: data sintetis dengan permintaan buatan simulator, selisih antar metode tidak diuji signifikansinya,
dan delapan bahan tidak punya riwayat sehingga tidak diberi estimasi. Rincian: README bagian 13 dan `reports/forecast/`.
Tim DS tidak melatih ulang model Gen AI; data intent hanya diaudit (`reports/audit_intent.json`).
