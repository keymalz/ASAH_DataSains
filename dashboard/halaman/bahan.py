"""Analitik Bahan: pengeluaran per bahan/kategori, ketidakterpenuhan, tren harga aktual."""

import altair as alt
import pandas as pd
import streamlit as st

import umum as U
from sultaf_ds import dashboard_data as D
from sultaf_ds import insight
from sultaf_ds import keputusan as K


def _tabel_bahan(f: pd.DataFrame) -> None:
    t = D.analitik_bahan(f)
    st.dataframe(
        t.rename(columns={"item_total": "item", "item_selesai": "item selesai", "item_urgent": "item urgent",
                          "pct_urgent": "% urgent", "total_pengeluaran_tercatat_idr": "pengeluaran tercatat (Rp)",
                          "cakupan_harga_pct": "cakupan harga %", "pct_tidak_terpenuhi_penuh": "% tidak penuh"}),
        hide_index=True, width="stretch")
    st.caption("Pengeluaran kosong = belum ada harga aktual tercatat untuk bahan itu (bukan Rp0).")


def tampilkan() -> None:
    p = U.butuh_data()
    if p is None:
        return
    f = p.items
    st.caption(f"Periode terpilih {p.ringkas()}.")

    st.subheader("Semua bahan")
    _tabel_bahan(f)

    st.subheader("1. Ke mana uang paling banyak keluar?")
    kons = K.konsentrasi_pengeluaran(f)
    kons = kons.dropna(subset=["total_pengeluaran_tercatat_idr"]) if len(kons) else kons
    if kons.empty:
        st.info("Belum ada pembelian berharga pada filter ini.")
    else:
        baris_kat = kons.set_index("kategori")
        pilih = st.selectbox("Kategori yang diperiksa", list(baris_kat.index), key="kep-kategori")
        t = baris_kat.loc[pilih]
        k = st.columns(3)
        k[0].metric("Pengeluaran kategori", U.rupiah(t["total_pengeluaran_tercatat_idr"]))
        k[1].metric("Porsi dari total tercatat", U.persen(t["porsi_dari_total_tercatat_pct"]))
        k[2].metric("Item berharga / terbeli", f"{int(t['item_terbeli_dengan_harga'])} / {int(t['item_terbeli'])}")
        r = K.rincian_kategori(f, pilih)
        st.markdown("**Alasan** - bahan penyumbang di kategori ini:")
        st.dataframe(r["per_bahan"][["nama_bahan", "total_pengeluaran_tercatat_idr", "item_terbeli",
                                     "item_terbeli_dengan_harga"]], hide_index=True, width="stretch")
        st.markdown("**Baris pendukung** - item terbeli; yang belum berharga di paling atas:")
        st.dataframe(r["baris"], hide_index=True, width="stretch")
        st.markdown("**Usulan tindakan**\n" + "".join(f"\n- {x}" for x in r["tindakan"]))

    st.subheader("2. Bahan apa yang paling sering tidak terpenuhi?")
    daftar = K.sering_tidak_terpenuhi(f)
    if daftar.empty:
        st.info("Tidak ada item sebagian atau gagal pada filter ini. Item PENDING tidak dihitung.")
    else:
        st.caption("Diurutkan dari jumlah kejadian. Persentase dari sampel kecil mudah menyesatkan.")
        st.dataframe(daftar, hide_index=True, width="stretch")
        info = daftar.set_index("id_bahan")
        pilih = U.pilih_bahan("Bahan yang diperiksa", info, "kep-bahan")
        t = info.loc[pilih]
        k = st.columns(3)
        k[0].metric("Tidak terpenuhi penuh", f"{int(t['kejadian'])} dari {int(t['item_selesai'])} item")
        k[1].metric("Persentase", U.persen(t["pct_tidak_terpenuhi_penuh"]))
        k[2].metric("Sebagian / gagal", f"{int(t['item_sebagian'])} / {int(t['item_gagal'])}")
        r = K.rincian_bahan(f, pilih)
        st.markdown("**Alasan yang tercatat**")
        st.dataframe(r["alasan"], hide_index=True, width="stretch")
        st.markdown("**Baris pendukung**")
        st.dataframe(r["baris"], hide_index=True, width="stretch")
        st.markdown("**Usulan tindakan**\n" + "".join(f"\n- {x}" for x in r["tindakan"]))

    st.subheader("3. Bagaimana harga aktual satu bahan bergerak?")
    punya = f[f["harga_aktual_per_satuan"].notna()]
    if punya.empty:
        st.info("Belum ada harga aktual tercatat pada filter ini.")
    else:
        info = punya.drop_duplicates("id_bahan").set_index("id_bahan")[["nama_bahan"]].sort_values("nama_bahan")
        idb = U.pilih_bahan("Bahan", info, "tren-bahan")
        tren = D.tren_harga(f, idb)
        satuan = punya.loc[punya["id_bahan"] == idb, "satuan_baku"].iloc[0]
        chart = alt.Chart(tren).mark_line(point=True, color=U.WARNA).encode(
            x=alt.X("bulan:O", title=None, axis=alt.Axis(labelAngle=-45)),
            y=alt.Y("harga_median_per_satuan:Q", title=f"Rp per {satuan} (median)"),
            tooltip=["bulan", alt.Tooltip("harga_median_per_satuan:Q", format=",.2f"), "n_item"])
        st.altair_chart(chart, width="stretch")
        st.caption("Median harga aktual per satuan baku dari item yang harganya tercatat. Ini bukan harga penawaran; "
                   "bulan dengan sedikit item (kolom n_item) kurang bisa diandalkan.")
        with st.expander("Tabel"):
            st.dataframe(tren, hide_index=True, width="stretch")

    st.subheader("Insight otomatis (aturan, bukan model)")
    U.blok_insight([insight.pemenuhan(f, p.label), insight.urgensi(f, p.label)])
