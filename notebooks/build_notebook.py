"""Membuat notebooks/01_audit_cleaning_eda.ipynb dari sel di bawah, lalu menjalankannya.

    .venv\\Scripts\\python notebooks\\build_notebook.py

Notebook membaca output run_pipeline.py (jalankan pipeline dulu).
"""

from pathlib import Path

import nbformat
from nbconvert.preprocessors import ExecutePreprocessor

HERE = Path(__file__).resolve().parent
md, code = nbformat.v4.new_markdown_cell, nbformat.v4.new_code_cell

cells = [
    md("""# Audit, Cleaning, dan EDA Pengadaan Bahan Sultaf (DS - Kemal)

**Status data: SELURUHNYA SINTETIS / SIMULASI.** Katalog, resep, dan penawaran berasal dari
`dataset_sintetis_sultaf_jogja_MENTAH.xlsx` (sintetis). Histori belanja dibuat oleh
`src/sultaf_ds/simulate.py` (seed 20261204) karena histori transaksi Sultaf belum ada.
Semua angka di notebook ini **hanya berlaku untuk skenario simulasi** dan tidak menggambarkan
kondisi bisnis Sultaf. Harga penawaran tidak sama dengan pengeluaran.

Urutan: (1) masalah & pertanyaan bisnis, (2) hasil audit dan cleaning, (3) tiga pertanyaan bisnis,
(4) kelayakan model FR-09, (5) asumsi dan batasan.

Jalankan ulang: `python run_pipeline.py` lalu `python notebooks/build_notebook.py`."""),
    md("""## 1. Masalah bisnis dan peran data

Dari wawancara 22 Okt 2026 (Use Case UMKM): koki mencatat kebutuhan di kertas/WhatsApp, Pak Arif berkeliling
pasar mencari toko dengan spesifikasi yang tepat, dan menu Nasi Mandhi pernah sold out karena bahan terlambat.
Peran data: (a) katalog bahan + spesifikasi + alias agar permintaan seragam, (b) direktori supplier + riwayat
ketersediaan agar staf tahu toko alternatif, (c) catatan hasil belanja agar manajemen melihat status dan rekap biaya.

**Pertanyaan bisnis**
1. Bahan apa yang paling sering tidak terpenuhi atau hanya terpenuhi sebagian?
2. Kelompok bahan atau supplier mana yang menyumbang pengeluaran tercatat terbesar?
3. Bahan mana yang perlu dicek ketersediaannya lebih awal atau perlu kandidat supplier cadangan?"""),
    code("""import json, sys
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()
sys.path.insert(0, str(ROOT / 'src'))
from sultaf_ds import kpi

pd.set_option('display.max_colwidth', 90)
P = ROOT / 'data/processed'
kat = pd.read_csv(P / 'katalog_bahan.csv')
riw = pd.read_csv(P / 'riwayat_penawaran.csv', parse_dates=['tanggal_harga'])
kom = pd.read_csv(P / 'komposisi_resep.csv')
toko = pd.read_csv(P / 'toko.csv')
sim = pd.read_csv(ROOT / 'data/simulation/histori_belanja_simulasi.csv', parse_dates=['waktu_permintaan', 'waktu_pembelian'])
qa = json.loads((ROOT / 'reports/qa_summary.json').read_text(encoding='utf-8'))

# gaya grafik: tanda tipis, grid samar, teks abu-abu (palet referensi dataviz)
BLUE, ORANGE, INK, INK2, GRID = '#257de0', '#f47230', '#191919', '#666666', '#e7e7e7'
plt.rcParams.update({'axes.edgecolor': '#c2c2c2', 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'axes.grid.axis': 'x',
                     'grid.color': GRID, 'grid.linewidth': 0.8, 'axes.axisbelow': True, 'font.size': 10,
                     'axes.titlesize': 12, 'axes.titlecolor': INK, 'axes.titlelocation': 'left'})
print('Dibuat pada:', qa['dibuat_pada'])"""),
    md("## 2. Hasil audit dan cleaning\n\nJumlah baris mentah vs bersih. Detail aturan: `reports/qa_report.md`."),
    code("""inp = qa['input']['baris_mentah_per_sheet']
pd.DataFrame({'baris_mentah': inp}).join(pd.Series(qa['output_baris'], name='baris_bersih').rename(
    {'katalog_bahan': 'Katalog Bahan', 'resep_standar': 'Resep Standar', 'komposisi_resep': 'Komposisi Resep',
     'riwayat_penawaran': 'Supplier dan Penawaran', 'intent_berlabel': 'Kalimat Intent Berlabel',
     'kasus_uji_draft': 'Kasus Uji Draft Belanja'}))"""),
    code("""pd.DataFrame(qa['review_per_isu'])"""),
    code("""print('Relasi/kunci yang putus:', sum(r['baris_putus'] for r in qa['relasi_dan_kunci']))
pd.read_csv(ROOT / 'reports/rekonsiliasi_baris.csv')[['sheet_mentah', 'baris_mentah', 'dipertahankan',
    'duplikat_identik_digabung', 'duplikat_bertentangan_tidak_dipakai', 'dikeluarkan', 'selisih', 'cocok']]"""),
    md("""**Rekonsiliasi:** setiap baris mentah punya status (dipertahankan / duplikat digabung / dikeluarkan + alasan)
di `data/review/lineage_baris_mentah.csv`. Kolom `selisih` harus 0; pipeline berhenti bila tidak."""),
    code("""print('Rekonsiliasi kasus uji Gen AI (304 baris, tidak ada yang dibuang):')
pd.DataFrame(qa['rekonsiliasi_kasus_uji'])"""),
    md("""**Kasus uji:** 273 baris dicek dengan rumus resep (272 cocok; TC009 gagal karena resep roti pita menulis
`10 pcs` sedangkan satuan baku `lembar`), 8 baris bahan langsung (7 cocok; TC027 "telur 2 kg" -> 32 butir
**tidak bisa diverifikasi** karena kunci itu menyiratkan 16 butir/kg, konversi yang ditolak supervisor), dan 23 baris
status non-OK yang semuanya konsisten dengan data bersih."""),
    code("""pd.read_csv(ROOT / 'reports/perbandingan_v1.csv')[['tabel', 'pemeriksaan', 'dibandingkan', 'sama', 'beda']]"""),
    md("""**Cara membaca:** pipeline dibangun dari file mentah, lalu dibandingkan dengan v1 (referensi cleaning).
Beda yang tersisa disengaja: (1) harga telur per kg dan roti pita per pak tidak dikonversi ke butir/lembar karena
butuh berat per butir/isi kemasan, (2) satu komposisi `10 pcs` roti pita tidak dianggap `10 lembar`,
(3) dua spesifikasi kosong dibiarkan kosong, (4) `penawaran_terkini` menampilkan observasi terakhir dan, bila harga
terakhir outlier/kosong, harga valid sebelumnya berlabel `FALLBACK_HISTORIS_*` (bukan harga terkini terverifikasi).

**Validasi vs evaluasi independen.** Outlier v1 tertangkap 104/104 tanpa alarm palsu, tetapi angka ini **in-sample**:
aturan disesuaikan sambil melihat label v1 (kasus telur). Evaluasi independen memakai anomali yang disuntikkan ke
deret baru (seed belum pernah dipakai):"""),
    code("""v = pd.read_csv(ROOT / 'reports/validasi_independen_outlier.csv')
v[(v.skenario == 'seri_sintetis_baru')][['varian', 'kelompok', 'diharapkan_tertangkap', 'n', 'tertangkap', 'recall_pct']]"""),
    md("""Anomali besar (x2,5 ke atas, /3 ke bawah, salah ketik nol) tertangkap; anomali halus x1,5 dan x0,5 **tidak**
tertangkap sama sekali (batas ambang 2,0/0,4). Varian kausal (dipakai untuk fitur model) tidak bisa menilai
3 minggu pertama setiap deret. Anomali buatan ini juga berasal dari asumsi DS, jadi belum mewakili kesalahan input
nyata di Sultaf."""),
    md("""### Contoh bukti transformasi (dari file mentah ke bersih)"""),
    code("""ex = riw[['id_toko', 'id_bahan', 'tanggal_sumber', 'tanggal_harga', 'aturan_tanggal', 'harga_sumber',
           'harga_per_satuan', 'satuan_harga', 'harga_per_satuan_baku']]
ex.groupby('aturan_tanggal').head(1).head(6)"""),
    code("""pd.concat([ex[ex.harga_sumber.str.contains('rb', na=False)].head(2), ex[ex.harga_sumber.str.startswith('Rp', na=False)].head(2),
           ex[ex.harga_sumber.isin(['0', '-', 'N/a', 'nan'])].head(3)])"""),
    code("""kom[kom.flag_cleaning.notna()][['recipe_id', 'id_bahan', 'jumlah_sumber', 'satuan_sumber', 'jumlah_untuk_porsi_dasar', 'satuan', 'flag_cleaning']]"""),
    md("""## 3. Data histori belanja simulasi

Grain: satu baris per item permintaan. Status: `TERBELI_PENUH`, `TERBELI_SEBAGIAN`, `GAGAL`, `PENDING`.
Asumsi skenario ada di `data/simulation/asumsi_simulasi.json`."""),
    code("""print('Periode:', sim.waktu_permintaan.min().date(), 's.d.', sim.waktu_permintaan.max().date())
print('Permintaan:', sim.request_id.nunique(), '| item:', len(sim))
sim.status.value_counts().to_frame('item')"""),
    code("""r = kpi.ringkasan_pengeluaran(sim)
pd.Series(r).to_frame('nilai')"""),
    md("""**Cakupan harga.** Dari item yang terbeli, hanya `cakupan_harga_pct` yang harganya tercatat. Sisanya
(harga belum dicatat, atau harga per kg telur yang tidak bisa diubah ke per butir) **tidak dihitung sebagai Rp0**.
Jadi total Rp adalah batas bawah dan harus selalu ditampilkan bersama cakupan harganya."""),
    code("""sim.loc[sim.status.isin(kpi.TERBELI), 'catatan_harga'].value_counts().to_frame('item terbeli')"""),
    md("""## 4. Pertanyaan 1: bahan yang paling sering tidak terpenuhi penuh

Definisi: `% tidak terpenuhi penuh = (item SEBAGIAN + item GAGAL) / item selesai`.
Denominator = item berstatus PENUH, SEBAGIAN, atau GAGAL untuk bahan itu (PENDING tidak dihitung).
Hanya bahan dengan minimal 20 item selesai yang diperingkat agar persentase tidak terlalu dipengaruhi sampel kecil."""),
    code("""ful = kpi.pemenuhan_per_bahan(sim)
top = ful[ful.item_selesai >= 20].head(12)
top[['id_bahan', 'nama_bahan', 'item_selesai', 'item_sebagian', 'item_gagal', 'pct_tidak_terpenuhi_penuh', 'pct_kuantitas_terpenuhi']]"""),
    code("""d = top.iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 5))
sb = 100 * d.item_sebagian / d.item_selesai
gg = 100 * d.item_gagal / d.item_selesai
ax.barh(d.nama_bahan, sb, color=BLUE, height=0.6, label='terbeli sebagian', edgecolor='white', linewidth=2)
ax.barh(d.nama_bahan, gg, left=sb, color=ORANGE, height=0.6, label='gagal', edgecolor='white', linewidth=2)
for y, (tot, n) in enumerate(zip(d.pct_tidak_terpenuhi_penuh, d.item_selesai)):
    ax.text(tot + 0.4, y, f'{tot:.0f}% dari {n} item', va='center', color=INK2, fontsize=9)
ax.set_xlabel('% item selesai yang tidak terpenuhi penuh (SIMULASI)')
ax.set_title('Bahan dengan % item tidak terpenuhi penuh tertinggi (min. 20 item)')
ax.legend(frameon=False, loc='lower right'); ax.set_xlim(0, top.pct_tidak_terpenuhi_penuh.max() * 1.35)
plt.tight_layout(); plt.show()"""),
    code("""sim[sim.status.isin(['TERBELI_SEBAGIAN', 'GAGAL'])].alasan_ketidakpenuhan.value_counts().to_frame('item')"""),
    md("""**Temuan (simulasi):** lima teratas adalah cabai bubuk, kacang arab, paprika bubuk, pala biji, dan bumbu baharat
(20-27% item tidak terpenuhi penuh). Selisih antarbahan kecil (16-27%) dan jumlah item per bahan kecil (22-107),
jadi urutannya belum stabil. Alasan terbanyak adalah stok toko terbatas (330 dari 537 item tidak penuh),
bukan tidak ada toko sama sekali (5 item).
**Keputusan pengguna:** koki dapat mengajukan bahan-bahan ini lebih awal, dan staf membawa daftar toko kedua.
Ini hasil aturan simulasi, belum bukti kondisi pasar Jogja."""),
    md("""## 5. Pertanyaan 2: pengeluaran tercatat terbesar per kelompok bahan dan per toko

Definisi: jumlah `total_biaya_aktual` item terbeli yang harganya tercatat. Denominator cakupan = item terbeli
di kelompok itu. Kelompok tanpa satu pun harga tercatat ditampilkan kosong, bukan Rp0."""),
    code("""kat_sp = kpi.pengeluaran_per(sim, 'kategori')
kat_sp.assign(total_juta_rp=(kat_sp.total_pengeluaran_tercatat_idr / 1e6).round(1))[
    ['kategori', 'total_juta_rp', 'porsi_dari_total_tercatat_pct', 'item_terbeli', 'cakupan_harga_pct']]"""),
    code("""d = kat_sp.dropna(subset=['total_pengeluaran_tercatat_idr']).iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 5.5))
ax.barh(d.kategori, d.total_pengeluaran_tercatat_idr / 1e6, color=BLUE, height=0.6)
for y, (v, c) in enumerate(zip(d.total_pengeluaran_tercatat_idr / 1e6, d.cakupan_harga_pct)):
    ax.text(v + 1, y, f'Rp{v:,.1f} jt · harga tercatat {c:.0f}%', va='center', color=INK2, fontsize=9)
ax.set_xlabel('Pengeluaran tercatat, juta Rp (SIMULASI, setahun)')
ax.set_title('Pengeluaran tercatat per kelompok bahan')
ax.set_xlim(0, d.total_pengeluaran_tercatat_idr.max() / 1e6 * 1.45)
plt.tight_layout(); plt.show()
print('Kelompok tanpa harga tercatat sama sekali:', kat_sp[kat_sp.total_pengeluaran_tercatat_idr.isna()].kategori.tolist())"""),
    code("""ts = kpi.pengeluaran_per(sim.merge(toko[['id_toko', 'nama_toko', 'tipe_toko']], left_on='id_toko_aktual', right_on='id_toko', how='left'), 'nama_toko')
ts.head(8).assign(total_juta_rp=lambda x: (x.total_pengeluaran_tercatat_idr / 1e6).round(1))[
    ['nama_toko', 'total_juta_rp', 'porsi_dari_total_tercatat_pct', 'item_terbeli', 'cakupan_harga_pct']]"""),
    md("""**Temuan (simulasi):** daging menyumbang porsi terbesar pengeluaran tercatat walau jumlah itemnya kecil,
karena harga per kg tinggi. Unggas punya cakupan harga rendah karena harga telur per kg tidak bisa dihitung per butir.
Nama toko adalah lokasi publik, tetapi transaksi dan harganya simulasi: tabel toko **tidak boleh** dibaca sebagai
belanja Sultaf di toko tersebut. **Keputusan pengguna:** manajemen bisa fokus memantau harga daging dan meminta
staf mencatat harga telur per butir/per kemasan agar rekap lengkap."""),
    md("""## 6. Pertanyaan 3: bahan yang perlu dicek lebih awal atau perlu supplier cadangan

Aturan transparan (bukan model):
* **siapkan supplier cadangan** bila toko berstatus `tersedia` di minggu penawaran terakhir ≤ 2;
* **cek lebih awal** bila % item simulasi tidak terpenuhi penuh ≥ 20%, atau % observasi penawaran
  8 minggu terakhir yang `habis`/`terbatas` ≥ 25%.
Denominator observasi = baris penawaran (toko × minggu) bahan itu dalam 8 minggu terakhir yang status
ketersediaannya **diketahui** (status kosong tidak dihitung sebagai tersedia maupun habis)."""),
    code("""prio = kpi.bahan_prioritas(sim, riw, kom, kat)
prio[['id_bahan', 'nama_bahan', 'kategori', 'n_toko_tersedia_minggu_terakhir', 'pct_obs_habis_atau_terbatas',
      'pct_tidak_terpenuhi_penuh', 'siapkan_supplier_cadangan', 'cek_ketersediaan_lebih_awal', 'alasan']]"""),
    md("""**Temuan (simulasi):** rempah impor seperti saffron, sumac, loomi, dan za'atar hanya punya sedikit toko
berstatus tersedia di minggu penawaran terakhir, dan semuanya toko produk Timur Tengah (T14-T16). Roti pita hanya
`terbatas` di satu swalayan. Air mawar belum punya satu pun penawaran di data.
**Keputusan pengguna:** daftar ini bisa tampil sebagai label "cek lebih awal / siapkan toko cadangan" di
dashboard, dan menjadi daftar pertanyaan pertama ke Sultaf: toko mana yang biasa dipakai untuk bahan-bahan ini."""),
    md("""## 7. Kelayakan model FR-09 (untuk Fariz)

* **Tidak layak:** memprediksi *kapan stok habis*. Tidak ada data stok, pemakaian harian, atau penerimaan barang.
* **Bisa dieksperimenkan:** estimasi kuantitas permintaan mingguan per bahan dari histori simulasi
  (`outputs/fr09/fr09_kuantitas_mingguan.csv`, spesifikasi di `fr09_spesifikasi.json`). Fitur hanya dari minggu
  sebelumnya; test = 20% minggu **lengkap** terakhir. Minggu 30 Nov 2026 hanya berisi 1 hari sehingga
  ditandai `minggu_lengkap = False` dan tidak ikut train/test.
* Audit kebocoran: fitur 300 baris sampel dihitung ulang hanya dari data sebelum minggu target dan semuanya sama.
  Fitur harga Phase 1 memakai flag outlier dua sisi (melihat 3 minggu ke depan). Ini kebocoran kecil yang
  mengubah 3 dari 2.809 nilai, dan sekarang diganti flag kausal.
* Kolom `info_n_item_minggu_target` dihitung dari minggu target itu sendiri: **bukan fitur**.
* Hasil model pada data ini hanya membuktikan pipeline berjalan; model akan mempelajari aturan simulator.
* MAE/RMSE harus dilaporkan **per satuan** (g, ml, butir, lembar), tidak digabung lintas satuan."""),
    code("""print(json.dumps(qa['fr09']['audit_kebocoran'], indent=1))
pd.read_csv(ROOT / 'outputs/fr09/baseline_test.csv')"""),
    md("""## 8. Asumsi dan batasan

1. Semua data sintetis; histori belanja = simulasi berseed. Angka tidak boleh disajikan sebagai kondisi Sultaf.
2. Harga penawaran ≠ pengeluaran. Pengeluaran hanya dari kolom `harga_aktual_per_satuan` simulasi.
3. Tanggal berformat angka dibaca hari-bulan-tahun; terbukti konsisten karena 100% tanggal jatuh di hari Senin.
4. Harga kosong, `-`, `N/a`, atau `0` dianggap tidak diketahui, tidak diisi 0.
5. Konversi satuan hanya dalam dimensi yang sama (massa/volume/satuan hitung identik). ml↔g, kg↔butir, pak↔lembar tidak ditebak.
6. Kategori bahan dan atribut toko diambil dari v1 (`config/enrichment_*.csv`, asal-usul di `config/PROVENANCE.json`)
   karena tidak ada di file mentah. Cleaning tetap berjalan tanpa file itu (`run_pipeline.py --tanpa-enrichment`).
7. Target 40% hemat waktu dan 0% sold out tidak bisa dibuktikan dari data ini; tetap berstatus target."""),
]

nb = nbformat.v4.new_notebook(cells=cells, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3"}})
out = HERE / "01_audit_cleaning_eda.ipynb"
ExecutePreprocessor(timeout=300, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(HERE)}})
nbformat.write(nb, out)
print("Notebook dijalankan dan disimpan:", out)
