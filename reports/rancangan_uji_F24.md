# Rancangan uji F24: pengaruh satu fitur (USULAN ke Fariz)

**Status: sudah dijalankan 8 Des 2026** atas permintaan pemilik pekerjaan DS, diperluas ke tiga jendela. Hasil: `f24/README.md`. Pembahasan dengan Fariz **belum** dilakukan. Di bawah ini rancangan awal, tidak diubah.

## Pertanyaan

Apakah `harga_median_penawaran_minggu_lalu` memperbaiki prediksi kuantitas diminta mingguan?

## Dua lengan

| Lengan | Fitur |
|---|---|
| A (sekarang) | `id_bahan`, `lag_1`, `lag_2`, `rata2_4_minggu_sebelumnya`, `harga_median_penawaran_minggu_lalu`, `bulan`, `is_ramadan` |
| B | sama, **tanpa** `harga_median_penawaran_minggu_lalu` (indikator harga kosongnya ikut hilang) |

## Yang dibuat sama

- Data: `fr09_kuantitas_mingguan.csv`, dimuat lewat `muat_fr09.muat_split`.
- Periode: fit pada train sebelum 2026-07-20; evaluasi pada validasi **2026-07-20 s.d. 2026-09-07** (8 minggu, 424 baris), sama dengan eksperimen `1f36684`.
- Baris: sama persis (`ready_rows` hanya menyaring berdasarkan fitur riwayat).
- Preprocessing: sama, di-fit di bagian fit saja.
- Model: Linear Regression (utama, tanpa tuning). Decision Tree sebagai pendamping dengan hyperparameter yang **dibekukan** dari `konfigurasi_eksperimen.json`. Catatan: hyperparameter itu dipilih saat fitur harga ada, jadi sedikit menguntungkan lengan A.
- **Test tidak disentuh.**

## Ukuran dan aturan baca (ditetapkan sebelum dijalankan)

1. Utama: median MAE relatif per bahan (definisi Fariz), A dan B.
2. Selisih MAE per baris (B − A) per satuan, selang 95% dari bootstrap per minggu.
3. Pembanding tetap: rata-rata 4 minggu (0,623 pada validasi).

| Hasil | Kesimpulan |
|---|---|
| Selang melewati nol | Pengaruh fitur tidak terbukti; pilih yang lebih sederhana (B) |
| B lebih buruk, selang seluruhnya di atas nol | Fitur dipertahankan |
| B lebih baik, selang seluruhnya di bawah nol | Fitur dibuang |

Hasil apa pun dilaporkan. Tidak mengganti fitur lalu mengulang sampai ada yang "menang".

## Batasan yang harus ikut ditulis

- `simulate.py` tidak memakai harga untuk membentuk permintaan. Secara rancangan, fitur harga **diperkirakan tidak berpengaruh**. Uji ini memeriksa alur dan disiplin evaluasi, bukan hubungan harga dan permintaan di Sultaf.
- Jika tampak berpengaruh, curigai kebetulan (8 minggu, bootstrap kasar) sebelum menganggapnya temuan.
- Pengaruh `is_ramadan` **tidak bisa** diuji di jendela ini karena tidak ada minggu Ramadan di dalamnya.

## Hasil yang diharapkan

Satu skrip, satu tabel (A, B, selisih, selang), dan satu paragraf kesimpulan berlabel SIMULASI.
