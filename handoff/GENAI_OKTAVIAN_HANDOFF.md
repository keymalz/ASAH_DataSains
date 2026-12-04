# Handoff DS → Oktavian (Gen AI)

**Status: READY FOR HANDOFF.** Belum dibahas dengan Oktavian, jadi pemetaan intent di bawah masih **usulan**.

DS tidak mengubah arsitektur atau kode di branch `AE_deployment`. Semua data di sini **sintetis**.

## 1. Data yang siap dipakai

**Paket siap kirim:** `handoff/paket_ai_engineer/` (zip: jalankan `python scripts/build_paket_ai_engineer.py`). Isinya file-file di bawah, ditambah JSON yang sudah sesuai `GenerateRequest` AE (lolos validasi Pydantic) dan peta kode ↔ UUID. Panduan lengkap ada di `paket_ai_engineer/README.md`.

| File | Isi | Catatan |
|---|---|---|
| `data/processed/katalog_bahan.csv` | 61 bahan: `id_bahan`, `nama_bahan`, `alias_nama` (dipisah `\|`), `spesifikasi`, `satuan_baku`, `kategori` | Bisa dikirim sebagai `catalog`. AE memakai UUID: lihat bagian 4 |
| `data/processed/resep_standar.csv` | 20 menu: `recipe_id`, nama, `porsi_dasar` | Resep umum, **bukan** resep internal Sultaf |
| `data/processed/komposisi_resep.csv` | 211 baris (resep, bahan, jumlah untuk porsi dasar, satuan baku) | 1 baris tanpa jumlah: R009/B056 roti pita `10 pcs` (lihat TC009) |
| `data/processed/penawaran_terkini.csv` | harga & ketersediaan terakhir per toko-bahan | Kirim sebagai `supplier_offers` **hanya** baris berharga. Lihat aturan di bawah |
| `data/processed/intent_berlabel.csv` | 578 kalimat, 7 label | Semua template sintetis (`is_synthetic=True`) |
| `data/processed/kasus_uji_draft.csv` | 304 baris kasus uji asli | **Fixture evaluasi historis**; tidak diubah |
| `data/evaluation/kasus_uji_usulan_revisi.csv` | TC027-R1 (usulan) | Status PROPOSED |
| `reports/rekonsiliasi_kasus_uji.csv` | hasil cek 304 baris terhadap data bersih | |

**Aturan `supplier_offers` untuk skema AE** (`price_per_unit_idr ≥ 0`, `available: bool`):
- Baris tanpa harga **dihilangkan**, jangan dikirim 0.
- `available = ketersediaan_observasi_terakhir == "tersedia"`. Akibatnya status `terbatas` dan status tidak diketahui hilang informasinya. Usul: tambah field opsional `availability`.
- Harga `FALLBACK_HISTORIS_*` (31 dari 436 pasangan) adalah harga lama. Sebaiknya tidak dikirim, atau kirim dengan catatan "harga lama".

## 2. Usulan pemetaan intent (7 label DS → 4 intent AE)

Jumlah kalimat per label DS:

| Label DS | n | Usulan intent AE | Tipe pemetaan | Perlu diskusi? |
|---|---|---|---|---|
| `buat_draft_belanja` | 140 | `procurement_request` | satu-ke-satu | tidak |
| `ubah_porsi` | 52 | `procurement_request` | banyak-ke-satu | **ya**. Kalimat seperti "eh salah, 20 porsi" hanya bermakna bila ada konteks draft sebelumnya. Perlu diputuskan: dilabeli sebagai follow-up, atau ditangani di luar klasifikasi |
| `tanya_resep` | 67 | `procurement_request` atau `general_faq` | **ambigu** | **ya**. "komposisi falafel 15 porsi apa aja" bisa berarti minta draft, bisa juga hanya bertanya |
| `cari_toko` | 87 | `supplier_inquiry` | satu-ke-satu | tidak |
| `cek_harga` | 110 | `supplier_inquiry` | banyak-ke-satu | ringan. Perbedaan harga vs toko hilang |
| `cek_ketersediaan` | 80 | `supplier_inquiry` | banyak-ke-satu | **ya**. Beberapa kalimat bisa dibaca sebagai `urgent_stockout` |
| `di_luar_topik` | 42 | **bukan intent**: `in_scope=false`, `intent=null` (outcome `out_of_scope`) | - | **ya**. Ada kalimat seperti "jam berapa resto buka besok?" yang bisa dianggap `general_faq` usaha |

**Celah:**
- `urgent_stockout` **tidak punya data latih sama sekali** di dataset DS.
- `general_faq` hanya bisa diisi dari sebagian `tanya_resep` atau `di_luar_topik`, dan itu pun setelah dilabel ulang.
- Bila 4 intent dipakai, dataset perlu ditambah atau dilabel ulang. Akurasi pada kalimat template juga akan terlalu optimistis.

## 3. Kasus uji yang perlu keputusan

| Case | Pesan | Kunci asli | Hasil cek DS | Alasan | Usulan |
|---|---|---|---|---|---|
| **TC009** (baris 107) | "shawarma ayam 30 porsi tolong hitungin" | B056 roti pita = 30 `lembar` | TIDAK_COCOK (11 bahan lain cocok) | Resep R009 menulis roti pita `10 pcs`, sedangkan satuan baku katalog `lembar`. DS tidak menyamakan pcs = lembar tanpa dasar, jadi komposisi bersihnya kosong | Oktavian/Sultaf konfirmasi: untuk roti pita, apakah 1 pcs = 1 lembar? Bila ya, faktornya dicatat bersumber di `config/konversi_khusus.csv` |
| **TC027** (baris 277) | "butuh telur 2 kg" | B047 = 32 `butir`, status OK | TIDAK_BISA_DIVERIFIKASI | Kunci menyiratkan 16 butir/kg. Faktor ini tidak bersumber dan **ditolak supervisor** | TC027 asli **tetap** sebagai fixture historis. Usulan tambahan **TC027-R1**: status `PERLU_KLARIFIKASI_SATUAN`, outcome AE `needs_clarification`, jumlah kosong, dengan pertanyaan klarifikasi ke koki |

Ringkasan rekonsiliasi 304 baris:
- 272 cocok dan 1 tidak cocok (kelompok resep);
- 7 cocok dan 1 tidak bisa diverifikasi (bahan langsung);
- 23 status non-OK konsisten.

Tidak ada kasus yang dibuang.

## 4. Keputusan yang dibutuhkan

1. Pemetaan 7 → 4 di atas, terutama `ubah_porsi`, `tanya_resep`, `cek_ketersediaan`, dan `di_luar_topik`.
2. Sumber data untuk `urgent_stockout`.
3. TC009: pcs = lembar untuk roti pita?
4. TC027-R1 diterima sebagai kasus tambahan?
5. ID: AE menerima ID string (`B001` atau ID app), atau app menyediakan UUID?
