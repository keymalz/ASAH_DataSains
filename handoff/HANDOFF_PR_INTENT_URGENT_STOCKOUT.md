# Handoff evaluasi intent urgent_stockout

Untuk tim Data Science dan agent yang mengerjakan tindak lanjut [PR #1 Asah_AE](https://github.com/oktavianprstyd/Asah_AE/pull/1).

## Acuan pekerjaan

- Gunakan `main` terbaru repo Asah_AE. Saat handoff dibuat, head GitHub adalah `1944caf71a0f5038064b28f18c45ac98942d7a03`. Buat revisi data dan laporan di branch terpisah repo Data Science. Pakai checkout Asah_AE sebagai acuan evaluasi.
- Dataset PR ada di `data_science/handoff/paket_ai_engineer/03_intent/usulan_urgent_stockout_v2/`. Isinya 60 calon data latih dan satu set uji beku berisi 24 contoh urgent serta 16 pengecoh.
- Evaluasi Docker sebelumnya mereproduksi hasil Linear SVM. Baseline mendeteksi 13 dari 24 contoh urgent dengan 1 dari 16 alarm palsu. Kandidat dengan tambahan DS mendeteksi 24 dari 24 dengan 2 dari 16 alarm palsu. Angka tersebut berasal dari data sintetis yang penulis latihannya juga menulis set uji.
- Tujuan pekerjaan ini adalah menyiapkan **data revisi dan perbandingan model kandidat** untuk direview AE sebelum keputusan pemasangan.

## Keputusan label untuk kandidat

`urgent_stockout` berarti pengguna menyampaikan kebutuhan tindakan segera atau dampak operasional yang jelas akibat stok habis atau kritis. Kapitalisasi, tanda seru, dan kata “habis” saja belum menentukan urgensi.

| Contoh | Perilaku yang diharapkan |
| --- | --- |
| “Garam habis!!” | Perlakukan sebagai laporan kondisi stok. Cek atau klarifikasi kebutuhan restock. |
| “Garam habis, pesanan siang ini ketahan.” | Label `urgent_stockout`. |
| “Cek saffron masih ada berapa?” | Pertanyaan stok biasa. |
| “Kenapa daging kambing perlu dimarinasi?” | FAQ sesuai taksonomi yang sudah ada. |

Tinjau tiga contoh keluarga `K15` di data tambahan. Simpan catatan per baris berisi ID, label lama, label usulan, dan alasannya. Cek taksonomi pada dataset dan kontrak yang aktif. Jika laporan stok biasa tidak punya label yang sesuai di dataset latih, letakkan contoh K15 yang ambigu di berkas review terpisah untuk keputusan AE.

## Urutan kerja

1. Pertahankan `urgent_stockout_tantangan_beku.csv` persis seperti saat PR #1 masuk. Catat SHA-256 berkas. Buat versi revisi data tambahan dan catatan perubahan label. Jaga `row_id` unik dan pertahankan skema kolom.
2. Siapkan set uji kedua dengan contoh yang ditulis reviewer lain jika tersedia. Isi dengan laporan stok biasa, kebutuhan mendesak, FAQ, pencarian supplier, permintaan belanja terencana, dan pesan di luar cakupan. Bekukan teks dan label sebelum melihat prediksi model. Catat siapa penulisnya dan apakah penulisnya independen dari penulis data latih.
3. Jalankan pembanding di Docker menggunakan kode dan versi dependensi yang sama untuk setiap kandidat. Bandingkan **A** data baseline AE, **B** baseline + data DS dari PR #1, dan **C** baseline + data DS hasil revisi. Catat commit, versi scikit-learn, seed, jumlah contoh per kelas, serta perintah reproduksinya.
4. Gunakan `tools/train_intent.py` dengan `LABELS` dan `OUT` diarahkan ke direktori evaluasi sementara. Pastikan satu keluarga pola tetap berada di sisi split yang sama. Cek overlap teks setelah normalisasi di antara data latih dan kedua set uji. Gunakan set uji untuk pengukuran akhir. Jika ada tuning, pakai split validasi terpisah di data latih.
5. Ukur Linear SVM untuk ketiga kandidat pada kedua set uji yang sama. Jika ikut menjalankan Logistic Regression, laporkan hasilnya sebagai pembanding. Pakai jumlah dan persentase untuk recall urgent, precision urgent, dan false positive urgent. Sertakan macro F1 dan contoh kesalahan beserta label asalnya. Jangan menyamakan skor dari split internal berbeda dengan hasil pada set uji yang sama.
6. Siapkan hasil untuk review AE. Simpan artefak eksperimen di luar `models/intent/` yang dibaca aplikasi. Keputusan merge revisi, mengganti model aktif, dan deploy dilakukan setelah review.

## Hasil yang dikirim balik

- Link branch atau diff yang berisi data revisi, catatan label K15, dan manifest set uji.
- Tabel baseline vs data PR #1 vs revisi, dipisah per set uji. Sertakan kasus FAQ atau laporan stok biasa yang masih salah terbaca urgent.
- Bukti hash set uji beku, ringkasan pemeriksaan overlap, versi dependensi, dan perintah Docker untuk replikasi.
- Rekomendasi singkat **pakai**, **revisi lagi**, atau **tahan**, dengan alasan berdasarkan perubahan recall dan alarm palsu. Jika reviewer independen belum tersedia, tandai set uji kedua sebagai draf dan laporkan keterbatasannya.

Model intent dipakai untuk memahami jenis permintaan. Klasifikasi urgent tidak memberi izin mengubah stok, menyetujui pembelian, atau mengirim Telegram. Alur operasional tetap **Koki mengajukan → Manajemen menyetujui → backend mengirim ringkasan**.
