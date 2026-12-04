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
>    - `urgent_stockout` belum ada contoh kalimatnya sama sekali.
> 2. **TC009 (shawarma).** Roti pita di resep ditulis `10 pcs`, padahal satuan bakunya `lembar`. Aku nggak mau asal nyamain pcs = lembar. Menurutmu gimana?
> 3. **TC027 ("telur 2 kg" → 32 butir).** Kuncinya ngasumsiin 16 butir/kg, dan asumsi ini ditolak supervisor. TC027 aslinya tetap aku simpan apa adanya. Aku cuma nambahin usulan TC027-R1 yang expected-nya minta klarifikasi (`needs_clarification`). Oke nggak kalau dipakai?
>
> Satu lagi soal `supplier_offers`: harga yang kosong aku buang, nggak aku kirim sebagai 0, karena skema AE wajib `price ≥ 0`.
