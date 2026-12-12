"""Ringkasan Belanja (Procurement Overview): angka utama, tren bulanan, item belum terpenuhi, bahan prioritas."""

import pandas as pd
import streamlit as st

import umum as U
from sultaf_ds import dashboard_data as D
from sultaf_ds import insight


def tampilkan() -> None:
    p = U.butuh_data()
    if p is None:
        return
    f, ref = p.items, U.referensi()
    h = D.hitung(f)
    r = h["ringkasan"]
    st.caption(f"Periode terpilih {p.ringkas()} (tanggal permintaan). "
               f"{U.angka(r['item_total'])} item, {U.angka(r['item_pending'])} masih menunggu.")

    k = st.columns(4)
    k[0].metric("Pengeluaran tercatat", U.rupiah(r["total_pengeluaran_tercatat_idr"]))
    k[1].metric("Cakupan harga", U.persen(r["cakupan_harga_pct"]))
    k[2].metric("Item terpenuhi penuh", U.angka((f["status"] == "TERBELI_PENUH").sum()))
    k[3].metric("Item tidak terpenuhi (gagal)", U.angka((f["status"] == "GAGAL").sum()))
    st.caption(f"Dari item yang sudah selesai: {U.persen(r['pct_terpenuhi_penuh'])} penuh, "
               f"{U.persen(r['pct_terbeli_sebagian'])} sebagian, {U.persen(r['pct_gagal'])} gagal. "
               "Pengeluaran = harga aktual yang tercatat, bukan harga penawaran.")
    if r["item_terbeli_tanpa_harga"]:
        st.warning(f"{r['item_terbeli_tanpa_harga']} dari {r['item_terbeli']} item terbeli belum punya harga. "
                   "Pengeluaran di atas adalah batas bawah, bukan total sebenarnya.")

    kiri, kanan = st.columns(2)
    with kiri:
        st.subheader("Pengeluaran per bulan")
        U.batang(h["per_bulan"], "bulan", "Bulan")
        st.caption("Bulan di ujung rentang bisa tidak penuh.")
    with kanan:
        st.subheader("Pengeluaran per kategori")
        U.batang(h["per_kategori"], "kategori", "Kategori", mendatar=True)

    with st.expander("Lihat sebagai tabel (bulan, kategori, toko)"):
        toko = h["per_toko"].assign(toko=h["per_toko"]["id_toko_aktual"].map(
            ref["toko"].set_index("id_toko")["nama_toko"]).fillna("(toko tidak dicatat)"))
        st.dataframe(h["per_bulan"], hide_index=True, width="stretch")
        st.dataframe(h["per_kategori"], hide_index=True, width="stretch")
        st.dataframe(toko.drop(columns="id_toko_aktual").set_index("toko"), width="stretch")

    st.subheader("Insight otomatis (aturan, bukan model)")
    st.caption("Dihitung ulang dari filter yang aktif. Tiap insight menyebut buktinya dan batasannya.")
    U.blok_insight([insight.pengeluaran(f, p.label), insight.pemenuhan(f, p.label)])

    st.subheader("Item belum terpenuhi")
    st.caption("Status menunggu, sebagian, atau gagal. Terbaru di atas.")
    if h["belum_penuh"].empty:
        st.success("Tidak ada pada filter ini.")
    else:
        st.dataframe(h["belum_penuh"], hide_index=True, width="stretch")

    st.subheader("Bahan prioritas (aturan, bukan prediksi model)")
    st.caption(
        f"Pemenuhan: item terpilih {p.mulai:%d/%m/%Y} - {p.selesai:%d/%m/%Y}. Ketersediaan toko: 8 minggu penawaran "
        f"terakhir sampai {p.selesai:%d/%m/%Y}, dari data penawaran SINTETIS. Masuk daftar bila toko berstatus "
        "'tersedia' di minggu terakhir <= 2, atau item tidak terpenuhi penuh >= 20%, atau penawaran "
        "habis/terbatas >= 25%. Bahan dengan sedikit item bisa berpersentase tinggi secara kebetulan.")
    pr = D.prioritas(f, ref, p.selesai, p.kategori, p.bahan)
    if pr.empty:
        st.info("Tidak ada bahan yang memenuhi aturan, atau belum ada data penawaran sampai tanggal itu.")
    else:
        ya = {True: "ya", False: "tidak"}
        # st.table membungkus teks, sehingga alasan terbaca utuh
        st.table(pd.DataFrame({
            "Bahan": pr["nama_bahan"], "Alasan": pr["alasan"],
            "Supplier cadangan": pr["siapkan_supplier_cadangan"].map(ya),
            "Cek lebih awal": pr["cek_ketersediaan_lebih_awal"].map(ya),
            "Item selesai": pr["item_selesai"].map(lambda v: "belum ada" if pd.isna(v) else f"{int(v)}"),
            "Tidak penuh": pr["pct_tidak_terpenuhi_penuh"].map(lambda v: "belum ada" if pd.isna(v) else U.persen(v)),
        }).set_index("Bahan"))
