"""Dashboard DS Sultaf (FR-16, FR-18). Jalankan dari folder data_science:

    .venv\\Scripts\\python -m streamlit run dashboard\\app.py

Semua angka dihitung oleh ``sultaf_ds.kpi``; berkas ini hanya menampilkan.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds import dashboard_data as D  # noqa: E402
from sultaf_ds import item_import as I  # noqa: E402

LEDGER_DIR = Path(os.environ.get("SULTAF_LEDGER_DIR", ROOT / "data" / "client_batches"))
LEDGER = {True: LEDGER_DIR / "ledger_item_uji.csv", False: LEDGER_DIR / "ledger_item_lapangan.csv"}
SIMULASI = "Histori simulasi (demo)"
SUMBER = {SIMULASI: None, "Unggahan: uji/simulasi": True, "Unggahan: data lapangan": False}
WARNA = "#2a78d6"

st.set_page_config(page_title="Dashboard DS Sultaf (lokal)", layout="wide")


@st.cache_data
def referensi() -> dict:
    return D.muat_referensi(ROOT)


@st.cache_data
def simulasi() -> pd.DataFrame:
    return D.muat_simulasi(ROOT)


def muat(sumber: str) -> pd.DataFrame | None:
    if sumber == SIMULASI:
        return simulasi()
    path = LEDGER[SUMBER[sumber]]
    if not path.exists():
        return None
    return D.siapkan(I.item_aktif(path, referensi()["katalog"]))


def rupiah(v) -> str:
    return "Tidak diketahui" if v is None or pd.isna(v) else "Rp" + f"{v:,.0f}".replace(",", ".")


def persen(v) -> str:
    return "-" if v is None or pd.isna(v) else f"{v:.1f}%".replace(".", ",")


def batang(df: pd.DataFrame, kolom: str, judul: str, mendatar: bool = False) -> None:
    d = df.dropna(subset=["total_pengeluaran_tercatat_idr"])
    if d.empty:
        st.info("Belum ada pembelian berharga untuk digambar.")
        return
    kategori = alt.Y(f"{kolom}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220)) if mendatar else \
        alt.X(f"{kolom}:O", title=None, axis=alt.Axis(labelAngle=-45))
    d = d.assign(juta=d["total_pengeluaran_tercatat_idr"] / 1e6)  # "M" di sumbu bisa terbaca miliar
    nilai = (alt.X if mendatar else alt.Y)("juta:Q", title="Rp juta (tercatat)")
    chart = alt.Chart(d).mark_bar(color=WARNA, cornerRadiusEnd=4).encode(
        tooltip=[alt.Tooltip(f"{kolom}:N", title=judul),
                 alt.Tooltip("total_pengeluaran_tercatat_idr:Q", title="Rp tercatat", format=",.0f"),
                 alt.Tooltip("item_terbeli:Q", title="Item terbeli"),
                 alt.Tooltip("cakupan_harga_pct:Q", title="Cakupan harga %")],
        **({"y": kategori, "x": nilai} if mendatar else {"x": kategori, "y": nilai}))
    st.altair_chart(chart, width="stretch")


def tab_ringkasan(items: pd.DataFrame, sumber: str) -> None:
    ref = referensi()
    awal, akhir = items["waktu_permintaan"].min().date(), items["waktu_permintaan"].max().date()
    with st.sidebar:
        st.header("Filter")
        rentang = st.date_input("Tanggal permintaan", (awal, akhir), min_value=awal, max_value=akhir,
                                key=f"tgl-{sumber}-{awal}-{akhir}")
        kategori = st.multiselect("Kategori", sorted(items["kategori"].dropna().unique()), key=f"kat-{sumber}")
        nama = ref["katalog"].set_index("id_bahan")["nama_bahan"]
        bahan = st.multiselect("Bahan", sorted(items["id_bahan"].unique(), key=lambda i: nama[i]),
                               format_func=lambda i: f"{nama[i]} ({i})", key=f"bhn-{sumber}")
        st.caption("Kosong = semua. Filter toko tidak disediakan karena item gagal tidak punya toko pembelian.")
    if len(rentang) != 2:
        st.info("Pilih tanggal akhir.")
        return
    mulai, selesai = rentang
    f = D.saring(items, mulai, selesai, kategori, bahan)
    h = D.hitung(f)
    if h["kosong"]:
        st.info("Tidak ada item pada filter ini. Longgarkan rentang tanggal, kategori, atau bahan.")
        return
    r = h["ringkasan"]
    st.caption(f"Periode terpilih {mulai:%d/%m/%Y} - {selesai:%d/%m/%Y} (tanggal permintaan). "
               f"{r['item_total']:,} item, {r['item_pending']:,} masih menunggu.".replace(",", "."))

    k = st.columns(4)
    k[0].metric("Pengeluaran tercatat", rupiah(r["total_pengeluaran_tercatat_idr"]))
    k[1].metric("Cakupan harga", persen(r["cakupan_harga_pct"]))
    k[2].metric("Item terpenuhi penuh", f"{int((f['status'] == 'TERBELI_PENUH').sum()):,}".replace(",", "."))
    k[3].metric("Item tidak terpenuhi (gagal)", f"{int((f['status'] == 'GAGAL').sum()):,}".replace(",", "."))
    st.caption(f"Dari item yang sudah selesai: {persen(r['pct_terpenuhi_penuh'])} penuh, "
               f"{persen(r['pct_terbeli_sebagian'])} sebagian, {persen(r['pct_gagal'])} gagal.")
    if r["item_terbeli_tanpa_harga"]:
        st.warning(f"{r['item_terbeli_tanpa_harga']} dari {r['item_terbeli']} item terbeli belum punya harga. "
                   "Pengeluaran di atas adalah batas bawah, bukan total sebenarnya.")

    kiri, kanan = st.columns(2)
    with kiri:
        st.subheader("Pengeluaran per bulan")
        batang(h["per_bulan"], "bulan", "Bulan")
        st.caption("Bulan di ujung rentang bisa tidak penuh.")
    with kanan:
        st.subheader("Pengeluaran per kategori")
        batang(h["per_kategori"], "kategori", "Kategori", mendatar=True)

    with st.expander("Lihat sebagai tabel (bulan, kategori, toko)"):
        toko = h["per_toko"].assign(toko=h["per_toko"]["id_toko_aktual"].map(
            ref["toko"].set_index("id_toko")["nama_toko"]).fillna("(toko tidak dicatat)"))
        st.dataframe(h["per_bulan"], hide_index=True, width="stretch")
        st.dataframe(h["per_kategori"], hide_index=True, width="stretch")
        st.dataframe(toko.drop(columns="id_toko_aktual").set_index("toko"), width="stretch")

    st.subheader("Item belum terpenuhi")
    st.caption("Status menunggu, sebagian, atau gagal. Terbaru di atas.")
    if h["belum_penuh"].empty:
        st.success("Tidak ada pada filter ini.")
    else:
        st.dataframe(h["belum_penuh"], hide_index=True, width="stretch")

    st.subheader("Bahan prioritas (aturan, bukan prediksi model)")
    st.caption(
        f"Pemenuhan: item terpilih {mulai:%d/%m/%Y} - {selesai:%d/%m/%Y}. Ketersediaan toko: 8 minggu penawaran "
        f"terakhir sampai {selesai:%d/%m/%Y}, dari data penawaran SINTETIS. Masuk daftar bila toko berstatus "
        "'tersedia' di minggu terakhir <= 2, atau item tidak terpenuhi penuh >= 20%, atau penawaran "
        "habis/terbatas >= 25%. Bahan dengan sedikit item bisa berpersentase tinggi secara kebetulan.")
    p = D.prioritas(f, ref, selesai, kategori, bahan)
    if p.empty:
        st.info("Tidak ada bahan yang memenuhi aturan, atau belum ada data penawaran sampai tanggal itu.")
    else:
        ya = {True: "ya", False: "tidak"}
        # st.table membungkus teks, sehingga alasan terbaca utuh
        st.table(pd.DataFrame({
            "Bahan": p["nama_bahan"], "Alasan": p["alasan"],
            "Supplier cadangan": p["siapkan_supplier_cadangan"].map(ya),
            "Cek lebih awal": p["cek_ketersediaan_lebih_awal"].map(ya),
            "Item selesai": p["item_selesai"].map(lambda v: "belum ada" if pd.isna(v) else f"{int(v)}"),
            "Tidak penuh": p["pct_tidak_terpenuhi_penuh"].map(lambda v: "belum ada" if pd.isna(v) else persen(v)),
        }).set_index("Bahan"))


def tab_perbarui() -> None:
    ref = referensi()
    st.write("Unggah CSV **item belanja** (satu baris per item). Diperiksa dulu, baru diterapkan. "
             "Data tersimpan hanya di komputer ini. CSV harga penawaran bukan untuk halaman ini.")
    st.download_button("Unduh template CSV (header saja)", ",".join(I.ISI) + "\n", "template_item_belanja.csv",
                       "text/csv")
    jenis = st.radio("Jenis data file ini", ["Uji / simulasi", "Data lapangan"], horizontal=True, index=None)
    asal = st.text_input("Asal data (wajib)", placeholder="contoh: skenario uji 8 Des / rekap dari admin")
    berkas = st.file_uploader("File CSV", type="csv")
    if "pesan" in st.session_state:
        st.success(st.session_state.pop("pesan"))
    if berkas is None or jenis is None or not asal.strip():
        st.info("Isi jenis data, asal data, dan pilih file untuk melihat ringkasan validasi.")
    else:
        uji = jenis == "Uji / simulasi"
        arg = (berkas.getvalue(), berkas.name, LEDGER[uji], ref["katalog"], ref["toko"], asal, uji)
        try:
            h = I.impor(*arg, terapkan=False)
        except ValueError as e:
            st.error(f"File ditolak: {e}")
        else:
            st.subheader("Ringkasan validasi (belum diterapkan)")
            k = st.columns(5)
            for kolom, (judul, kunci) in zip(k, [("Baris sah", "baris_sah"), ("Ditolak", "baris_ditolak"),
                                                 ("Item baru", "item_baru"), ("Diperbarui", "item_diperbarui"),
                                                 ("Tidak berubah", "item_tidak_berubah")]):
                kolom.metric(judul, h[kunci])
            if len(h["ditolak"]):
                st.dataframe(h["ditolak"], hide_index=True, width="stretch")
                st.caption("Baris ditolak tidak ikut diterapkan.")
            if h["status"] == "SUDAH_DIIMPOR":
                st.info("File ini sudah pernah diimpor. Tidak ada yang diubah.")
            elif h["item_baru"] + h["item_diperbarui"] == 0:
                st.info("Tidak ada perubahan yang bisa diterapkan.")
            elif st.button("Terapkan", type="primary"):
                hasil = I.impor(*arg)
                st.session_state["pesan"] = (f"Batch {hasil['batch_id']} diterapkan: {hasil['item_baru']} item baru, "
                                             f"{hasil['item_diperbarui']} diperbarui. Pilih sumber "
                                             f"'Unggahan: {'uji/simulasi' if uji else 'data lapangan'}' di samping.")
                st.rerun()

    st.subheader("Asal batch tersimpan")
    ada = [pd.read_csv(p) for p in LEDGER.values() if p.exists()]
    if not ada:
        st.caption("Belum ada batch.")
        return
    led = pd.concat(ada, ignore_index=True)
    st.dataframe(led.groupby(["batch_id", "sumber_data", "is_simulasi", "diimpor_pada"], as_index=False)
                 .agg(baris=("request_item_id", "size"), masih_aktif=("aktif", "sum")),
                 hide_index=True, width="stretch")


st.title("Dashboard belanja bahan - Sultaf (demo DS)")
sumber = st.sidebar.selectbox("Sumber data", list(SUMBER))
if sumber == "Unggahan: data lapangan":
    st.warning("Data unggahan berlabel lapangan. Belum diverifikasi oleh tim DS.")
else:
    st.warning("DATA SIMULASI / UJI. Bukan data operasional atau keuangan Sultaf Restaurant.")

ringkas, perbarui = st.tabs(["Ringkasan", "Perbarui data"])
with perbarui:
    tab_perbarui()
with ringkas:
    data = muat(sumber)
    if data is None or data.empty:
        st.info("Sumber ini belum punya data. Unggah file di tab 'Perbarui data'.")
    else:
        tab_ringkasan(data, sumber)
