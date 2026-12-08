# Draf final pesan tim (8 Des 2026), BELUM dikirim

Kirim manual. File bertanda *(lokal)* belum ada di GitHub; lampirkan filenya atau kirim setelah push.

## Fariz

> Riz, tiga hal ya.
> 1. FR-16 sama FR-18 ada namamu di timeline. Aku udah bikin versi lokalnya (dashboard Streamlit + unggah CSV item belanja), belum aku push. Kamu mau review atau pegang bagian mana? Biar nggak dobel kerja.
> 2. Eksperimen FR-09 udah aku review: bisa direproduksi dan nggak ada kebocoran, tapi di validasi rata-rata 4 minggu (0,623) masih di atas LR (0,638) dan DT (0,651). Menurutku kesimpulannya "baseline dipakai dulu". Detail: `data_science/reports/review_fr09_fariz.md`.
> 3. F24 udah aku jalanin (LR dengan vs tanpa harga minggu lalu, 3 jendela validasi, test nggak disentuh). Pengaruhnya kecil banget dan arahnya nggak konsisten, jadi default tetap rata-rata 4 minggu. Tolong cek ya, hasilnya aku lampirin.

Lampiran: `reports/f24/README.md` *(lokal)*.

## Zaidaan (Full-stack)

> Dan, dashboard DS sama contoh estimasi mingguan udah jalan di laptopku (data simulasi), belum nyambung ke web. Buat nyambungin aku butuh jawabanmu:
> 1. Branch dan skema mana yang jadi acuan? (`main` masih commit awal)
> 2. Transaksi belanja diambil dari mana: PostgreSQL atau SQLite? Dari baca kode kelihatannya kebelah, tolong dicek.
> 3. `RestockItem` bisa nunjuk ke `PesananItem`?
> 4. Bisa ada status + alasan per item?
> 5. `RestockItem.harga` itu per satuan atau total?
> 6. Dashboard sama estimasi mau ditampilin gimana: tautan ke Streamlit, atau web ambil JSON dari DS?
> 7. Ada lingkungan uji yang bisa aku pakai? Terus ID bahan di database dipadankan ke kode `B0xx` gimana?
> Contoh payload sama pemetaannya aku lampirin.

Lampiran: `contracts/contoh/skenario_e2e/README.md` dan `outputs/integration/estimasi_permintaan_mingguan.json` *(lokal)*. Review skema sudah ada di GitHub: `data_science/reports/review_integrasi_skema_2026-12-08.md`.

## Oktavian

> Okt, ada tiga keputusan yang masih nunggu kamu:
> 1. Pemetaan intent: 7 label DS ke 4 intent kamu, usulanku oke atau ada yang diubah?
> 2. TC009: roti pita 1 pcs = 1 lembar atau bukan? Kalau iya, sumbernya apa?
> 3. TC027-R1: telur "2 kg" dijawab minta klarifikasi satuan, setuju?
> Detailnya di `data_science/handoff/GENAI_OKTAVIAN_HANDOFF.md` (branch `ds/kemal-data-audit`).

## Supervisor (minta persetujuan push)

> Kak, izin minta persetujuan push branch `ds/kemal-data-audit` (repo private tim). Isinya kerjaan DS yang selama ini aku buat lokal: dashboard Streamlit + unggah CSV item belanja, tab Keputusan Belanja, kamus data ledger, uji fitur F24, contoh estimasi mingguan, dan bukti tesnya. Semua pakai data simulasi/uji. Sudah aku cek, nggak ada kredensial atau data transaksi asli. Tidak ada merge ke main, deploy, atau perubahan database, dan tidak menyentuh kode teman. Dashboard ini bagian Phase 4 yang aku kerjakan lokal sebelum ada persetujuan, jadi mohon arahannya: boleh aku push untuk direview?

