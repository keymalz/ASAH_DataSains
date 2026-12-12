# Matriks kepatuhan SRS: sisi Data Science

Diperbarui 12 Des 2026 (revisi setelah integrasi live, Docker, publikasi repo, dan PR lintas repo). Sumber: SRS tim A26-CS130 (Google Doc), tabel kebutuhan fungsional dan non-fungsional.
Status memakai skala yang sama dengan [`asah_checklist.md`](asah_checklist.md): **Terpenuhi**, **Sebagian**, **Belum Terpenuhi**.
Kolom "Cakupan DS" menyatakan bagian mana yang menjadi tanggung jawab repo ini; sisanya milik tim lain.

| ID | Kebutuhan (ringkas dari SRS) | Prioritas | Cakupan DS | Status | Bukti | Celah |
|---|---|---|---|---|---|---|
| FR-02 | Katalog bahan: CRUD, minimal 20 bahan terisi | Must | Data katalog | **Sebagian** | `data/processed/katalog_bahan.csv`: 61 bahan, kategori dan satuan baku, label dummy | CRUD, foto, supplier default ada di aplikasi web (Full-stack), bukan di repo ini. Isi katalog sintetis |
| FR-05 | Direktori supplier: minimal 10 supplier, jenis bahan, kontak, tautan Google Maps | Must | Data toko | **Sebagian** | `data/processed/toko.csv`: 16 toko, 16 tautan `link_maps`, alamat dari sumber publik | Kontak pribadi sengaja tidak dimasukkan (privasi); tampilan direktori ada di aplikasi web. Produk dan stok toko sintetis |
| FR-09 | Model prediksi: wrangling, minimal 2 model (LR vs DT), MAE/RMSE pada test 20%, tabel perbandingan dan alasan di README | Must | Penuh | **Terpenuhi** (data simulasi) | README bagian 13; `reports/forecast/`; `tests/test_forecasting.py` | Pertanyaan "kapan stok habis" tidak dijawab: data stok/pemakaian tidak ada. Target = kuantitas permintaan belanja. Tidak ada model ML yang dipasang karena baseline menang di validasi |
| FR-10 | Deployment free tier + README + panduan operasional + laporan UAT | Must | README, setup, Docker, CI | **Sebagian** | README 20 bagian (bagian 18: Docker, operasi, temuan 404); `Dockerfile`, `compose.yaml`; image dibangun dan dijalankan, sehat, 153 tes di container, uji browser terhadap container lulus (`reports/bukti_uji_container/`); repo privat `keymalz/asah_ds`, CI hijau (tes + build Docker) | **App belum live, tidak ada URL**: deploy butuh login akun pemilik ke Streamlit Community Cloud dan persetujuan supervisor. Laporan UAT belum dijalankan. Docker adalah syarat rekayasa tim, bukan kriteria SRS/Asah tersendiri, jadi tidak dihitung sebagai pemenuhan FR-10 |
| FR-12 | Kamus data | Should | Penuh | **Terpenuhi** | `reports/data_dictionary.md` / `.csv` | - |
| FR-14 | Klasifikasi intent: minimal 4 intent (tanya produk, permintaan belanja, **lapor stok habis**, lainnya), akurasi minimal 80% di set uji berlabel | Should | Data dan audit; model milik Gen AI | **Sebagian** | `data/processed/intent_berlabel.csv` (578 kalimat, 7 label), `reports/audit_intent.json`; Gen AI melatih 5 kelas termasuk `urgent_stockout` (80 kalimat dari 8 pola; macro F1 0,880 sintetis; split mereka bebas kebocoran). Usulan DS: 60 kalimat tambahan + tantangan beku, divalidasi dengan kode latih Gen AI (`outputs/integration/gen_ai/`, PR `Asah_AE#1`) | Akurasi ≥80% pada **set uji berlabel nyata** tidak terbukti: semua data sintetis, recall `urgent_stockout` Gen AI 0,50 pada uji mereka. Usulan DS belum ditinjau atau dipakai Gen AI dan ditulis pihak yang sama dengan tantangannya (optimistis); 2 dari 16 pengecoh jadi salah terbaca urgent. Model dan akurasi adalah tanggung jawab Gen AI |
| FR-16 | Dashboard DS Streamlit: filter periode, indikator pengeluaran, rekomendasi stok; tertaut atau tertanam di dashboard monitoring | Should | Dashboard | **Sebagian** | `dashboard/`, 11 tes AppTest, uji browser 3 lebar (lokal dan container); halaman Data backend (live ke backend lokal); tautan di aplikasi web: PR `Morxidia/asah_frontend#5` (dites di browser) | Tautan **belum di-merge** dan dashboard **belum di-deploy**; belum punya login sendiri. Rekomendasi stok = estimasi kebutuhan mingguan, bukan stok |
| FR-17 | Prediksi stok di web app: rekomendasi dari model DS tampil di dashboard monitoring | Should | Keluaran data | **Belum Terpenuhi** | `outputs/integration/estimasi_permintaan_mingguan.json` + halaman Prakiraan di Streamlit | Tidak tampil di aplikasi web. Tidak ada model ML; "stok hampir habis" tidak bisa dihitung tanpa data stok |
| FR-18 | Unggah CSV, grafik terbarui dalam 5 detik | Should | Penuh | **Terpenuhi** | Halaman Perbarui data; uji FR-18 di `tests/test_dashboard_app.py`; uji browser ~0,23 detik | Hanya pada dashboard Streamlit lokal. Pratinjau terisolasi; basis produksi tidak disentuh |
| FR-19 | Minimal 1 fitur baru diuji, efek dicatat di README | Should | Penuh | **Terpenuhi** | README bagian 14; `reports/f24/README.md` | Efek: tidak ada pengaruh praktis pada data simulasi |
| NFR-07 | Data dummy berlabel di dataset, README, dan UI | Must | Penuh | **Terpenuhi** | README bagian 2; kolom `label_data`/`is_synthetic`; banner di semua halaman (dites) | - |

## Konflik dokumen yang perlu diputuskan tim (tidak diselesaikan sepihak)

1. **Use case vs SRS**: dokumen use case menyebut ML inventory forecasting di luar scope MVP, sedangkan SRS FR-09 mewajibkan model prediksi.
   Keputusan DS: prakiraan dibuat sebagai alat bantu keputusan berlabel, tanpa kontrol stok otomatis. Perlu konfirmasi pemilik produk.
2. **Backend vs kontrak DS**: backend memakai ID integer; kontrak DS (v0.2.0, PROPOSED) memakai kode bahan `B001`. Pesanan tidak punya urgensi atau
   harga; pembelian tidak tertaut ke item pesanan. Pemenuhan dan urgensi baru bisa dihitung setelah skema diperluas (`docs/integrasi.md`).
3. **Jumlah bahan terencana vs teramati** (arahan menyebut 11 vs 9): sumbernya tidak ditemukan di repo; belum bisa dipastikan.
   Catatan di `docs/tracker.md` (ID DATA-07).
4. **Klaim hasil**: target 40% hemat waktu dan 0% *sold out* tidak bisa dibuktikan dengan data sintetis; ditulis sebagai hipotesis.
