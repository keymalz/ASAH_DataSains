"""Analitik Supplier: pengeluaran per toko tempat beli dan pasokan rawan dari data penawaran."""

import streamlit as st

import umum as U
from sultaf_ds import dashboard_data as D
from sultaf_ds import insight
from sultaf_ds import keputusan as K


def tampilkan() -> None:
    p = U.butuh_data()
    if p is None:
        return
    f, ref = p.items, U.referensi()
    st.caption(f"Periode terpilih {p.ringkas()}.")

    st.subheader("Pengeluaran per supplier (toko tempat dibeli)")
    s = D.analitik_supplier(f, ref["toko"])
    if s.empty or s["total_pengeluaran_tercatat_idr"].notna().sum() == 0:
        st.info("Belum ada pembelian berharga pada filter ini.")
    else:
        U.batang(s, "toko", "Toko", mendatar=True)
        st.dataframe(s.drop(columns="id_toko_aktual").rename(columns={
            "total_pengeluaran_tercatat_idr": "pengeluaran tercatat (Rp)", "porsi_dari_total_tercatat_pct": "porsi %",
            "cakupan_harga_pct": "cakupan harga %"}), hide_index=True, width="stretch")
        st.caption("Dihitung dari item yang berhasil dibeli dan punya harga aktual. Item GAGAL tidak punya toko beli, "
                   "jadi tidak masuk perbandingan antar supplier. Ini bukan penilaian kualitas supplier.")

    st.subheader("Bahan mana yang pasokannya rawan?")
    st.caption("Dari data PENAWARAN SINTETIS, 8 minggu sampai tanggal akhir filter (tanggal awal tidak berpengaruh). "
               "Harga penawaran bukan pengeluaran aktual.")
    risiko = K.risiko_supplier(ref, p.selesai, p.kategori, p.bahan)
    if risiko.empty:
        st.info("Tidak ada bahan rawan pada filter ini, atau belum ada data penawaran sampai tanggal itu.")
    else:
        info = risiko.set_index("id_bahan")
        pilih = U.pilih_bahan("Bahan rawan", info, "kep-supplier")
        t = info.loc[pilih]
        r = K.rincian_supplier(ref, pilih, p.selesai)
        k = st.columns(3)
        k[0].metric("Toko tersedia, minggu terakhir", int(t["n_toko_tersedia_minggu_terakhir"]))
        k[1].metric("Habis/terbatas, 8 minggu",
                    f"{int(t['n_obs_tidak_tersedia'])} dari {int(t['n_obs_status_diketahui'])}")
        k[2].metric("Dipakai di resep", int(t["n_resep"]))
        st.markdown(f"**Baris pendukung** - observasi sampai {r['tanggal_terakhir']:%d/%m/%Y}:")
        st.dataframe(r["baris"], hide_index=True, width="stretch")
        st.markdown("**Usulan tindakan**\n" + "".join(f"\n- {x}" for x in r["tindakan"]))

    st.subheader("Insight otomatis (aturan, bukan model)")
    U.blok_insight([insight.pasokan(ref, p.selesai, p.kategori, p.bahan, p.label)])
