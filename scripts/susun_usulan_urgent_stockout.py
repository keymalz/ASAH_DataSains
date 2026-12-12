"""Susun usulan data SINTETIS kelas urgent_stockout untuk tim Gen AI (tidak mengubah apa pun milik mereka).

Dua berkas, skema kolom sama dengan docs/intent-labels-oktavian-proposal.csv (+ kolom ``keluarga``/``peran``):

* ``urgent_stockout_tambahan_v2.csv``  60 kalimat tulis-tangan (20 keluarga x 3 gaya). Calon tambahan data latih.
  Satu keluarga = satu pola komunikasi; saat membagi latih/uji, satu keluarga harus utuh di satu sisi.
* ``urgent_stockout_tantangan_beku.csv``  24 kalimat urgent + 16 pengecoh berlabel kelas lain. DIBEKUKAN: tidak boleh
  dipakai untuk melatih, memilih model, atau menyetel ambang. Hanya untuk mengukur.

Semua kalimat fiktif, ditulis oleh DS (bukan pesan koki Sultaf), dan belum ditinjau Oktavian: status
``DS_USULAN_SINTETIS_V2``. Label ``urgent_stockout`` mengikuti definisi di docs/intent-labeling-review.md milik Gen AI:
pernyataan stok DAPUR habis/kritis + butuh tindakan segera; "toko X kosong?" tetap ``supplier_inquiry``.
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "integration" / "gen_ai"
STATUS = "DS_USULAN_SINTETIS_V2"
KOLOM = ["row_id", "text", "label_ds_asli", "intent_ae_usulan", "in_scope_usulan", "butuh_konteks_draft", "alasan",
         "status", "is_synthetic", "keluarga", "peran"]

TAMBAHAN = {
    "K01 laporan habis + dampak menu": [
        "minyak samin habis, kabsah malam ini nggak bisa jalan",
        "telur ayam di dapur ludes, shakshuka nggak bisa dibuat sama sekali",
        "tahini kosong, hummus dan baba ganoush berhenti produksi"],
    "K02 sisa kritis dilaporkan chef": [
        "chef bilang daging kambing tinggal dua kilo, besok ada reservasi 40 orang, perlu tambah hari ini juga",
        "sisa kapulaga hijau cuma sejumput, tolong masukkan belanja urgent sebelum jam makan siang",
        "bawang bombay di gudang tinggal 3 biji, dapur minta dibelikan sekarang"],
    "K03 minta ditandai urgent": [
        "tandai urgent: saffron habis",
        "catat darurat ya, roti pita udah habis dari tadi pagi",
        "urgent! garam kosong di dapur"],
    "K04 tenggat waktu": [
        "sebelum dinner jam 6 harus ada ayam broiler, stok dapur sudah kosong",
        "pesanan katering besok pagi, tepung terigu di dapur nggak ada sama sekali",
        "lima belas menit lagi jam makan siang dan daun mint di dapur habis total"],
    "K05 bahasa santai": [
        "bro minyak goreng abis nih, fryer nganggur, buruan beliin",
        "beras putih abis, tlg diurus segera ya",
        "gawat, gula pasir udah nol, teh jadi nggak bisa disajikan"],
    "K06 kata lain untuk habis": [
        "kehabisan yoghurt plain buat saus, kitchen nunggu stok masuk",
        "persediaan susu cair di dapur nihil, barista minta tambahan secepatnya",
        "mentega udah tidak tersisa sama sekali di lemari dapur"],
    "K07 beberapa bahan sekaligus": [
        "bawang putih, bawang merah, dan cabai rawit semua habis di dapur, belanja darurat sekarang",
        "stok tomat sama timun kosong, salad bar tidak bisa dibuka",
        "kurma dan almond tinggal bungkus kosong, dessert malam ini terancam"],
    "K08 dilaporkan staf lain": [
        "staf gudang lapor wortel sudah nol sejak kemarin, mohon diprioritaskan",
        "dari bagian grill: daging sapi nggak ada lagi, minta restock hari ini",
        "kasir bilang pesanan kopi arab ditolak terus karena kopi arabnya habis"],
    "K09 gaya laporan formal": [
        "Laporan stok kritis: kentang 0 kg, dapur utama, butuh pembelian hari ini.",
        "Pemberitahuan: air mawar habis, menu pencuci mulut tertunda, mohon tindak lanjut segera.",
        "Stok bunga lawang di dapur habis. Mohon dijadwalkan pembelian mendesak."],
    "K10 nada kaget": [
        "kok cengkeh sudah habis lagi? tolong belikan hari ini juga",
        "lho, kunyit bubuk kosong? kita perlu beli sekarang, bukan besok",
        "ya ampun santan udah nggak ada, bisa dibelikan sekarang?"],
    "K11 saat jam sibuk": [
        "lagi jam sibuk, lada hitam habis di tengah masak, tolong cari cepat",
        "pas service malam ini jahe habis, koki minta bantuan segera",
        "di tengah rush, cabai bubuk tinggal nol dan tiga meja menunggu"],
    "K12 kebutuhan melebihi sisa": [
        "terong ungu tinggal 0,5 kg padahal butuh 6 kg malam ini, kurang banget",
        "kita butuh 10 liter minyak zaitun hari ini tapi di dapur cuma sisa seliter, tolong beli urgent",
        "kacang arab tinggal 200 gram, hummus 3 porsi pun nggak cukup, butuh tambahan segera"],
    "K13 mendekati batas": [
        "peringatan: ketumbar biji di bawah batas aman, dapur hampir habis, tolong beli sekarang",
        "stok pala biji mepet banget, kalau tidak dibeli hari ini besok kosong",
        "cabai merah besar hampir habis, tolong dijadwalkan pembelian hari ini"],
    "K14 habis karena pemakaian besar": [
        "kemarin ramai banget, semua kismis terpakai, sekarang dapur nol dan perlu diisi cepat",
        "stok peterseli habis karena catering mendadak, tolong ditambah hari ini",
        "wijen putih dipakai semua buat acara tadi, sekarang kosong, butuh segera"],
    "K15 pesan sangat singkat": [
        "kapulaga lokal abis",
        "garam habis!!",
        "sumac nol"],
    "K16 minta dicatat atau dikabari": [
        "bisa tolong catat bahwa loomi habis dan perlu dibeli segera?",
        "tolong buatkan peringatan, za'atar di dapur sudah kosong",
        "bisakah kamu kabari tim belanja kalau paprika bubuk sudah habis hari ini?"],
    "K17 pengecekan pagi atau malam": [
        "pagi ini buka dapur, ternyata kayu manis batang kosong, tolong prioritaskan",
        "habis tutup semalam stok bawang bombay tinggal nol, tolong belanja pagi-pagi",
        "subuh tadi dicek, tidak ada lagi kopi arab di rak dapur, segera diisi ulang"],
    "K18 campur bahasa Inggris": [
        "we're out of saffron di dapur, need urgent purchase today",
        "stock tahini udah out, please restock asap",
        "kitchen ran out of minyak samin, tolong order sekarang"],
    "K19 menu terpaksa ditutup": [
        "menu kabsah kambing terpaksa ditutup karena daging kambing di dapur habis, tolong beli segera",
        "nasi mandi tidak bisa dijual, beras basmati dapur kosong, butuh tambahan sekarang",
        "kami stop jual roti isi karena roti pita habis, tolong dibelikan"],
    "K20 angka nol eksplisit": [
        "stok gula pasir di dapur sudah 0, tolong belanja",
        "sisa mentega: nol. mohon dibeli hari ini",
        "hitungan stok pagi ini: yoghurt plain 0 liter, perlu pembelian cepat"],
}
CATATAN_SINGKAT = "K15 pesan sangat singkat"

URGENT_TANTANGAN = [
    "aduh, bumbu baharat di dapur sudah ludes, tolong secepatnya dibelikan",
    "dapur kehabisan lemon sejak siang, minuman segar tidak bisa dibuat",
    "chef minta tolong, ayam broiler tinggal sisa dua potong, malam ini butuh banyak",
    "tolong tandai urgent untuk telur ayam, dapur sudah tidak punya sebutir pun",
    "ketumbar bubuk habis total padahal besok masak besar, belikan hari ini ya",
    "gudang dapur kosong melompong untuk daun mint, kebutuhan minuman malam ini",
    "paling lambat sore ini harus ada tomat di dapur, stok sudah nol",
    "barusan dicek: tepung terigu habis, roti nggak bisa dipanggang, tolong urus cepat",
    "stok teh hitam di dapur nggak ada lagi, pelanggan nunggu minum",
    "mohon prioritas, kismis sama almond habis, dessert sudah dipesan tamu",
    "habis nih santan, gulai nggak bisa dimasak, buruan beli",
    "lapor, bawang merah di rak dapur tinggal kulitnya, perlu beli segera",
    "kentang kosong di kitchen, tolong restock kilat",
    "darurat pagi ini: minyak goreng sudah habis dan penggorengan belum nyala",
    "daging sapi habis, sate nggak bisa jalan hari ini, tolong cari pembeliannya sekarang",
    "peringatan dapur: pala biji 0, jadwalkan belanja hari ini juga",
    "tolong kabari logistik, jahe di dapur habis dan minuman hangat tertunda",
    "wortel sudah nggak ada sama sekali di dapur, sup tidak bisa dimasak, mohon dibeli segera",
    "hari ini cabai rawit di dapur sudah kosong, tolong beli sebelum buka",
    "out of stock bawang putih di dapur, please buy urgently",
    "kacang arab habis, hummus kosong, tamu sudah pesan, tolong kejar belanja hari ini",
    "air mawar nol di dapur, tolong dimasukkan belanja darurat",
    "kapulaga hijau tidak tersisa, kopi arab nggak bisa disajikan, perlu stok sekarang",
    "mentega habis, pastry berhenti, tolong urus pembelian cepat",
]
# (kalimat, label, alasan). Pengecoh: mirip urgent di permukaan tetapi BUKAN laporan stok dapur habis.
PENGECOH = [
    ("toko Pasar Giwangan lagi kehabisan saffron nggak?", "supplier_inquiry", "stok TOKO, bukan dapur"),
    ("cek ketersediaan daging kambing di toko langganan hari ini", "supplier_inquiry", "ketersediaan supplier"),
    ("harga minyak samin terbaru di supplier berapa?", "supplier_inquiry", "cek harga"),
    ("cari toko yang jual tahini dan sedang ada stok", "supplier_inquiry", "cari toko"),
    ("supplier mana yang stok kapulaga hijaunya masih banyak?", "supplier_inquiry", "ketersediaan supplier"),
    ("apakah toko di Giwangan sedang kosong untuk roti pita, atau ada kiriman besok?", "supplier_inquiry",
     "stok toko; aturan Gen AI: 'supplier X kosong?' = supplier_inquiry"),
    ("buatkan daftar belanja untuk 30 porsi nasi kabsah ayam besok", "procurement_request", "draft belanja eksplisit"),
    ("tolong siapkan belanja bahan kebab untuk 20 orang", "procurement_request", "draft belanja eksplisit"),
    ("ubah jadi 25 porsi", "procurement_request", "ubah porsi; butuh konteks draft aktif"),
    ("bahan utama hummus apa saja?", "general_faq", "pertanyaan resep tanpa perintah belanja"),
    ("berapa gram beras basmati per porsi nasi kabsah?", "general_faq", "pertanyaan takaran"),
    ("apa beda sumac dan lemon kering di masakan timur tengah?", "general_faq", "pengetahuan bahan"),
    ("kenapa daging kambing harus dimarinasi semalam?", "general_faq", "pertanyaan teknik masak"),
    ("jam buka pasar induk hari minggu kapan?", "out_of_scope", "di luar cakupan data"),
    ("ulasan pelanggan minggu ini bagus nggak?", "out_of_scope", "ulasan pelanggan -> fitur sentimen"),
    ("lalu lintas ke arah pasar macet tidak?", "out_of_scope", "lalu lintas di luar cakupan"),
]


def baris(i, teks, label, alasan, keluarga, peran, awalan):
    return {"row_id": f"{awalan}{i:03d}", "text": teks, "label_ds_asli": "lapor_stok_habis" if label == "urgent_stockout" else "",
            "intent_ae_usulan": label, "in_scope_usulan": "false" if label == "out_of_scope" else "true",
            "butuh_konteks_draft": "true" if teks == "ubah jadi 25 porsi" else "false", "alasan": alasan,
            "status": STATUS, "is_synthetic": "True", "keluarga": keluarga, "peran": peran}


def susun():
    tambah, n = [], 0
    for keluarga, kal in TAMBAHAN.items():
        for t in kal:
            n += 1
            alasan = "stok dapur habis/kritis + butuh tindakan segera"
            if keluarga == CATATAN_SINGKAT:
                alasan += "; tanpa tindakan eksplisit, DIUSULKAN urgent dan perlu keputusan Oktavian"
            tambah.append(baris(n, t, "urgent_stockout", alasan, keluarga, "latih_calon", "UD2-"))
    tantangan = [baris(i + 1, t, "urgent_stockout", "stok dapur habis/kritis + butuh tindakan segera", f"T{i + 1:02d}",
                       "tantangan_beku", "UC-") for i, t in enumerate(URGENT_TANTANGAN)]
    tantangan += [baris(len(URGENT_TANTANGAN) + j + 1, t, lab, al, f"P{j + 1:02d}", "tantangan_beku_pengecoh", "UC-")
                  for j, (t, lab, al) in enumerate(PENGECOH)]
    return tambah, tantangan


def tulis(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=KOLOM)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    tambah, tantangan = susun()
    tulis(OUT / "urgent_stockout_tambahan_v2.csv", tambah)
    tulis(OUT / "urgent_stockout_tantangan_beku.csv", tantangan)
    print(len(tambah), len(tantangan))
