# Sumber yang dipakai, scope DS, dan perbedaan antardokumen

Dicek 4 Des 2026 (diperbarui di Phase 2 pada hari yang sama). Tautan library chatgpt.com tidak bisa dibuka dari sesi ini; dipakai salinan lokal di folder Downloads.

## Dokumen

| Dokumen | Status | Dipakai untuk |
|---|---|---|
| `dataset_sintetis_sultaf_jogja_MENTAH.xlsx` | Dibaca (sha256 `d4b564a0...`) | Input pipeline |
| `dataset_sintetis_sultaf_jogja_v1.xlsx` | Dibaca | Pembanding hasil cleaning + enrichment kategori/toko |
| A26-CS130 Interview dan Use Case UMKM.pdf | Dibaca | Masalah, pengguna, alur MVP, scope, indikator |
| [Asah 2026] Project Plan Template.docx | Dibaca (isi = Project Plan Sultaf) | Komitmen tim DS |
| SRS Asah Sultaf (Google Docs) | Dibaca lewat konektor | FR-09, FR-12, FR-16, FR-17, PIC, gate |
| [Asah 2026] Checklist Tech Stack (1).xlsx | Dibaca | Main Quest & Side Quest DS. File berbeda secara biner dari `Checklist Tech Stack.xlsx` (15 Nov), tetapi tanda DS sama: 3 item Main Quest bertanda 1 (identifikasi masalah, pertanyaan bisnis, temuan & rekomendasi). Tanda itu bukan bukti; bukti ada di `main_quest_bukti.md` |
| Timeline Capstone A26-CS130 (Sultaf).xlsx | Dibaca | PIC dan tanggal internal |
| [Asah 2026] Worksheet Capstone - A26-CS130.xlsx | Dibaca | Tenggat program |
| Copy of [Asah 2026] Project Brief Template.pdf | Dibaca | Cara melaporkan hasil aktual & bukti |
| Copy of InformationArchitechture(.drawio, (1).drawio) | Dibaca; kedua file identik | **Tidak dipakai**: isinya alur aplikasi volunteer (Opportunities, Organizations, Apply), tidak ada kaitan ke Sultaf |
| Aplikasi https://sultaf-restaurant.vercel.app/ | Tidak dibuka di sesi ini | Struktur data dibaca dari repo `Morxidia/asah_kece` (branch API-test, coba-gurat, AE_deployment) |
| Branch tim (dibaca 4 Des, Phase 2, read-only via `git show`) | `API-test` `533faea` (4 Des: `schema.sql` SQLite + `schema.postgres.sql`, tabel baru `barang_digunakan`), `coba-gurat` `81eae2b`, `AE_deployment` `f9e71fc`, `tampilan-gurat` `503d077` (tanpa skema DB) | Pemetaan di `contracts/KONTRAK_DATA_ANALITIK.md` bagian 5 |

## Perbedaan scope yang perlu diketahui saat mentoring

| Topik | Checklist resmi | Project Plan / SRS | Use Case UMKM |
|---|---|---|---|
| Model prediksi DS | Side Quest ("Model Prediksi untuk Fitur Aplikasi") | Must: FR-09 (LR vs Decision Tree, MAE/RMSE, test 20%) | "Peramalan stok otomatis berbasis ML" **di luar scope** |
| Dashboard interaktif | Side Quest | Should: FR-16 Streamlit | Dashboard monitoring status & pengeluaran (bukan analitik) |
| Kamus data | Side Quest (Penyediaan Data untuk Model AI) | Should: FR-12 | - |
| Metrik | sesuai jenis tugas | SRS: MAE/RMSE; Project Plan masih "MAE/F1-score" | - |
| Target hasil | - | SRS: 40% hemat waktu & 0% sold out tidak bisa dibuktikan | Indikator 40% dan 0% sold out |

Sikap DS: Main Quest dikerjakan dulu dan dibuktikan. FR-09 diperlakukan sebagai eksperimen estimasi kuantitas
permintaan pada data simulasi, bukan prediksi stok. Project Plan sendiri menyediakan cadangan:
"Fokus pada visualisasi deskriptif (EDA) yang akurat jika prediksi dinilai kurang andal."
40% dan 0% sold out tetap ditulis sebagai **target**, bukan hasil.

## Tanggal

| Tanggal | Hal | Sumber |
|---|---|---|
| 4-6 Des | Formulir Laporan Kemajuan (Individu) | Worksheet |
| 6 Des 23.59 WIB | Checkpoint 2 logbook | Worksheet |
| 6 Des | Gate MVP (Sprint 3) | SRS |
| 8 Des | Gate MVP | Timeline (berbeda dengan SRS, perlu diselaraskan) |
| 13 Des | Batas sesi mentoring Advisor | Worksheet |
| 20 Des 23.59 WIB | Project Brief & Final Deliverables | Worksheet |

## Yang belum bisa diverifikasi

* Tampilan dan alur aplikasi live (tidak dibuka; observasi read-only bisa dilakukan berikutnya).
* Apakah tim sudah menyepakati satu skema DB/kontrak API. Tiga branch masih berbeda dan `main` masih kosong. Usulan DS ada di `contracts/` (status PROPOSED).
* Isi tabel `barang_digunakan` di app: apakah sudah dipakai rutin. Ini menentukan apakah prediksi stok bisa dinilai ulang.
* Keabsahan alamat toko di lapangan (README v1: belum dicek satu per satu).
