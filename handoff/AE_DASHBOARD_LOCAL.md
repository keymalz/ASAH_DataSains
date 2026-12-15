# Hasil model AE pada dashboard DS

Integrasi lokal dibuat di atas main DS 7faca73. Halaman **Hasil Model AI** tersedia pada URL /ai.

## Isi halaman

- Tab Model AE menyediakan demo classifier intent, forecast pemakaian/sisa stok tujuh hari dan draft menu generatif melalui FastAPI.
- Main Quest AE ditunjukkan oleh data DS, penjelasan preprocessing, evaluasi LR/SVM dan interpretasi menu melalui provider cloud. Model intent adalah model utama klasifikasi; forecast dan sentimen melengkapi fitur.
- Demo forecast aktif memakai 84 hari sintetis untuk 14 bahan. Metriknya diekspor dari model serving aktif dan dibedakan dari evaluasi eksperimen 61 bahan serta estimasi permintaan mingguan DS.
- Ringkasan 59 anotasi parafrasa dari 52 ulasan sumber, prediksi sentimen dan aspek leksikon AE.
- Filter supplier dan sentimen, tren tanggal ulasan, rincian anotasi dibanding prediksi dan ekspor CSV.
- Direktori 25 supplier, cakupan ulasan, rating snapshot, tanggal akses dan URL sumber.
- Metrik sentimen, confusion matrix, perbandingan intent, RAG, eksperimen F&B dan provenance model.
- Form analisis ulasan langsung dari server Streamlit ke FastAPI AE, dengan penanganan kegagalan.

Filter halaman AE berlaku pada dataset ulasan. Filter transaksi global DS tetap dipakai pada halaman transaksi.

## Paket dan layanan

`outputs/integration/ae_models.json` adalah snapshot berversi hasil inferensi model sentimen aktif AE terhadap anotasi supplier publik. Paket mencakup hash model, checksum sumber dan metode aspek. Model sentimen dilatih pada data sintetis. Aspek memakai aturan leksikon dan negasi. Model F&B eksperimental ditampilkan sebagai hasil evaluasi.

Snapshot dibuat dari workspace integrasi melalui `.sultaf-vps-local/export_ds_ae.py` dengan AE Docker aktif. Perubahan sumber atau artefak memerlukan ekspor dan rebuild image DS.

Form langsung menggunakan environment server `SULTAF_AE_URL` dan `SULTAF_AE_TOKEN`. Operator memasukkan kunci melalui environment. Mode publik hanya menyediakan snapshot. Integrasi ini masih lokal dan belum dipublikasikan ke dashboard cloud DS.

Endpoint server demo: `POST /api/v1/intent/route`, `/stock/forecast`, `/procurement/generate` dan `/sentiment/analyze`. Token tidak dikirim ke browser. Draft generatif memakai konteks paket DS yang diekspor; pengajuan Koki dan approval Manajemen tetap melalui aplikasi FS.

Uji layanan lokal: intent pertanyaan supplier menghasilkan `supplier_inquiry`; forecast mengembalikan 14 bahan; draft Nasi Kebuli Kambing 30 porsi menghasilkan estimasi Rp889.650 dengan `generation_mode=gemini`. Hasil ini membuktikan satu panggilan provider berhasil, bukan jaminan akurasi percakapan keseluruhan. Halaman menandai fallback bila provider gagal.

## Pengujian

Gunakan target Docker `tes` dari repo ini, kemudian jalankan `python -m unittest discover -s tests -q` dengan `PYTHONPATH=/app/src`. Target runtime memiliki dependensi tampilan saja, sehingga suite pipeline memerlukan dependensi target tes.

Tes baru mencakup cakupan paket, filter supplier, filter kosong dan paket yang belum tersedia. Uji lokal tambahan memeriksa navigasi browser, inferensi langsung dan status layanan AE ketika gagal.


## Hasil verifikasi

186 tes DS bawaan lulus pada target Docker tes. Lima tes tambahan halaman AE lulus menggunakan dependency yang sama. Tes browser lokal mencakup empat tab dan form inferensi positif. Uji Streamlit mencakup inferensi negatif, filter kosong dan respons ketika layanan AE gagal.

Paket yang diuji berisi 25 supplier, 59 anotasi dari 52 ulasan sumber, dengan 43 prediksi positif dan 16 negatif. [Laporan terstruktur](AE_DASHBOARD_LOCAL_TESTS.json)

Pembaruan demo Model AE: suite penuh menjalankan 191 tes, dengan satu assertion kontrak baru salah membaca orientasi metrik. Assertion diperbaiki sesuai kontrak aktual; kelima tes dashboard lulus pada pengujian ulang. Sebanyak 186 tes bawaan lulus pada suite penuh. Demo layanan aktif intent, forecast dan generasi Gemini diuji terpisah melalui Streamlit AppTest.
