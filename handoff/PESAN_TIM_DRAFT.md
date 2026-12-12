# Draft pesan tim (kirim manual, edit dulu sesuai gaya kamu)

Belum ada yang dikirim. Ganti `<link>` dengan tautan branch setelah di-push.

---

## 1. Ke Fariz

> Riz, dataset buat FR-09 udah siap aku taruh di branch `ds/kemal-data-audit` (`data_science/outputs/fr09/`).
> Ringkasnya:
> - **Target:** jumlah bahan yang diminta per minggu per bahan. Ini bukan prediksi stok habis, soalnya data stok sama pemakaian harian belum ada.
> - **Split:** udah per waktu. Train sampai 7 Sep, test 14 Sep–23 Nov. Minggu terakhir yang cuma 1 hari aku buang.
> - **Fitur:** cuma lag, rata-rata 4 minggu, harga minggu lalu, bulan, sama Ramadan. Biar kolom yang bocor nggak kepakai, load-nya pakai `fr09_loader.muat_split`. Kalau minta kolom di luar allowlist, langsung error.
> - **Baseline:** udah ada per satuan, buat patokan LR sama Decision Tree. MAE/RMSE-nya dipisah per satuan ya, gram jangan digabung sama butir.
>
> Detail lengkapnya di `data_science/handoff/FARIZ_FR09_HANDOFF.md`.
>
> Usulku pembagiannya gini: kamu yang training, tuning, sama bikin tabel perbandingan. Aku jaga dataset, review kebocoran, sama bantu jawab pertanyaan soal data. Aku belum training model apa-apa, nunggu kita sepakat dulu. Cocok nggak, atau mau dibagi lain?
> Satu catatan penting: datanya simulasi, jadi angka MAE-nya nanti cuma buktiin pipeline jalan, belum akurasi di Sultaf.

---

## 2. Ke Full-stack (Akyaz, Zaidaan, Gurat)

> Halo, aku udah nyiapin usulan kontrak data DS ↔ app. Statusnya masih **PROPOSED**, jadi belum final dan masih bisa diubah:
> `data_science/contracts/KONTRAK_DATA_ANALITIK.md`, plus ringkasan buat kalian di `data_science/handoff/FULLSTACK_HANDOFF.md`.
>
> Intinya, supaya dashboard bisa nunjukin "item yang kebeli sebagian/gagal" sama rekap biaya, app perlu nyimpen data **per item**: status (PENDING / TERBELI_PENUH / TERBELI_SEBAGIAN / GAGAL), jumlah yang kebeli, harga beli aktual (boleh kosong, asal jangan 0), toko, sama alasan kalau nggak penuh.
> Di skema API-test sekarang belum ada status per item sama harga beli. Usulku nambah kolom aja, nggak ngubah yang lama (detailnya di bagian 5). Tapi keputusan sama migrasinya tetap di kalian ya, aku nggak nyentuh kode kalian.
>
> Ada beberapa yang perlu kita putusin bareng:
> 1. Basis skemanya mau API-test (SQLite/Postgres) atau coba-gurat (Prisma)?
> 2. Tipe ID gimana? App pakai integer, sedangkan AE pakai UUID.
> 3. Output DS mau disajikan sebagai file statis atau lewat endpoint?
>
> Btw, aku cek web live (sultaf-restaurant.vercel.app). Kayaknya masih build frontend yang pakai localStorage, belum manggil `/api`. Bener nggak? Ada waktu buat bahas 15–20 menit?

---

## 3. Ke Oktavian

> Tav, data buat Gen AI udah aku rapihin: katalog (61 bahan + alias), resep (20 menu, 211 komposisi), intent (578 kalimat), sama kasus uji. Ringkasannya di `data_science/handoff/GENAI_OKTAVIAN_HANDOFF.md`.
>
> Ada beberapa hal yang butuh pendapatmu:
> 1. **Intent.** Di data DS labelnya ada 7, sedangkan di AE cuma 4. Aku udah bikin usulan mapping. Yang masih ngambang:
>    - `ubah_porsi`: butuh konteks draft sebelumnya.
>    - `tanya_resep`: masuk draft atau FAQ?
>    - `cek_ketersediaan`: ada yang kebaca kayak urgent.
>    - `di_luar_topik`: "jam buka resto" itu termasuk FAQ nggak?
>    - `urgent_stockout`: di CSV usulanmu 0 contoh, tapi `tools/train_intent.py` sudah nambah 80 kalimat template. Usulan DS terbaru ada di bagian 5.
> 2. **TC009 (shawarma).** Roti pita di resep ditulis `10 pcs`, padahal satuan bakunya `lembar`. Aku nggak mau asal nyamain pcs = lembar. Menurutmu gimana?
> 3. **TC027 ("telur 2 kg" → 32 butir).** Kuncinya ngasumsiin 16 butir/kg, dan asumsi ini ditolak supervisor. TC027 aslinya tetap aku simpan apa adanya. Aku cuma nambahin usulan TC027-R1 yang expected-nya minta klarifikasi (`needs_clarification`). Oke nggak kalau dipakai?
>
> Satu lagi soal `supplier_offers`: harga yang kosong aku buang, nggak aku kirim sebagai 0, karena skema AE wajib `price ≥ 0`.

---

## 5. Ke Oktavian: mohon review PR data `urgent_stockout` (diperbarui 12 Des)

> Tav, aku udah buka PR data-only ke repo AE: https://github.com/oktavianprstyd/Asah_AE/pull/1 (cuma nambah file baru di `data_science/handoff/paket_ai_engineer/03_intent/usulan_urgent_stockout_v2/`, nggak ngubah kode atau model kamu).
> Isinya:
> - **60 kalimat tambahan** (20 keluarga × 3 gaya), kolom 1–9 sama persis dengan CSV usulanmu + `keluarga`, `peran`; label `urgent_stockout`, status `DS_USULAN_SINTETIS_V2`.
> - **Set tantangan beku** 40 kalimat (24 urgent + 16 pengecoh) yang nggak boleh dipakai buat latih atau tuning.
> - Aku jalanin `tools/train_intent.py` kamu apa adanya (jalur sementara, sklearn 1.9.1). Di tantangan beku: recall urgent LinearSVM **13/24 → 24/24**, LogReg **8/24 → 24/24**. Tapi pengecoh yang salah dibaca urgent naik **1 → 2 dari 16** (dua-duanya `general_faq`: "apa beda sumac dan lemon kering…" dan "kenapa daging kambing harus dimarinasi semalam?").
> - Skor internal split kamu setelah ditambah (macro-F1 0,968; 151 uji) nggak sebanding dengan 0,880 yang lama karena set ujinya beda.
>
> **Batasan jujur:** semua sintetis; tantangan ditulis orang yang sama dengan data tambahan, jadi 24/24 itu optimistis dan bukan akurasi lapangan. Kalimat keluarga K15 ("garam habis!!") butuh keputusanmu: urgent atau bukan? Pengecoh `out_of_scope` masih salah jadi `supplier_inquiry` (sudah begitu sebelum data ini).
>
> **Yang aku butuh dari kamu:** (1) review definisi `urgent_stockout` dan K15; (2) pakai / ubah / tolak PR-nya; (3) kalau dipakai, balas tertulis (komentar PR cukup) supaya aku bisa catat sebagai kesepakatan. Sebelum itu statusnya tetap "diusulkan", belum kuklaim disepakati.

---

## 6. Ke Fariz: konfirmasi rumusan masalah DS (untuk bukti Main Quest F3, opsional memperkuat)

> Riz, buat bukti F3 ("identifikasi masalah UMKM bersama tim + peran data") aku pakai dokumen tim yang udah ada: Interview & Use Case (22 Okt), Project Plan (kita berdua di baris "Analisis Tren & Prediksi Stok"), dan SRS. Rumusan DS-nya ada di README repo DS bagian 3 (https://github.com/keymalz/asah_ds, privat; aku bisa invite kamu kalau belum).
> Tolong baca bagian 3 itu, lalu balas satu kalimat di chat kalau sesuai: "rumusan masalah dan peran data di README bagian 3 sesuai dengan yang kita sepakati di Project Plan" (atau tulis koreksinya). Screenshot balasanmu bakal kulampirkan sebagai bukti kolaborasi. Aku nggak akan mencatat persetujuan sebelum kamu benar-benar balas.

---

## 7. Ke Full-stack (Akyaz, Zaidaan, Gurat): dua PR menunggu review (diperbarui 12 Des)

> Halo, ada dua PR dari DS di `asah_frontend`, nggak ada yang nyentuh `asah_api`:
> - #5 (https://github.com/Morxidia/asah_frontend/pull/5): tab "Analitik" khusus MANAJEMEN yang membuka dashboard DS (`VITE_ANALYTICS_URL`).
> - #6 (https://github.com/Morxidia/asah_frontend/pull/6): tab "Prakiraan Belanja" khusus MANAJEMEN, baca berkas JSON statis, berlabel simulasi (bukan prediksi stok habis, bukan model ML). PR ini bertumpuk di atas #5; setelah #5 di-merge tolong ubah base ke `main`.
> Keduanya `tsc`, build, dan eslint lolos, dites di browser per peran. Mohon review dan putuskan: (a) merge atau minta revisi; (b) bottom nav MANAJEMEN jadi 8 item, mau digabung ke "Analitik"?; (c) untuk data nyata nanti, prakiraan disajikan lewat endpoint ber-autentikasi, bukan berkas di `public/`.
> Dashboard DS publik (demo simulasi) belum ter-deploy; begitu ada URL-nya aku kabari buat `VITE_ANALYTICS_URL`.

