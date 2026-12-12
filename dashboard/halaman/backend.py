"""Data backend: pembelian tercatat dari API Full-stack (hanya tampil bila SULTAF_API_URL diatur)."""

import os

import pandas as pd
import streamlit as st

import umum as U
from sultaf_ds import api_adapter as A
from sultaf_ds import api_client as C

PESAN = {
    "konfigurasi": "Konfigurasi backend belum benar.",
    "autentikasi": "Backend menolak kredensial. Periksa SULTAF_API_KEY / SULTAF_API_TOKEN.",
    "jaringan": "Backend tidak terjangkau. Pastikan servernya hidup dan alamatnya benar "
                "(dari dalam Docker, localhost menunjuk ke container itu sendiri).",
    "skema": "Bentuk respons backend tidak sesuai kontrak yang dipahami DS.",
}


@st.cache_data(ttl=60, show_spinner="Mengambil data dari backend...")
def _ambil(url: str, kunci: str | None, token: str | None, label: str, timeout: float):
    return C.ambil_semua(C.Konfigurasi(url, kunci, token, label, timeout))


def tampilkan() -> None:
    try:
        if U.mode() == "manajemen":  # token milik pengguna yang sudah masuk; kunci statis dari environment diabaikan
            url = (os.environ.get("SULTAF_API_URL") or "").strip().rstrip("/")
            token = st.session_state.get("_token")
            k = C.Konfigurasi(url, None, token, (os.environ.get("SULTAF_API_LABEL") or "").strip() or C.LABEL_BAWAAN) \
                if url and token else None
        else:
            k = C.konfigurasi_dari_env()
    except C.ApiError as e:
        st.error(f"{PESAN[e.jenis]} {e}")
        return
    if k is None:
        st.info("Mode backend nonaktif. Atur SULTAF_API_URL dan SULTAF_API_KEY di environment untuk mengaktifkannya.")
        return
    st.warning(f"{k.label}. Sumber: {k.host}. Angka di halaman ini mencerminkan isi backend apa adanya; "
               "DS tidak memverifikasi bahwa itu transaksi operasional.")
    if st.button("Muat ulang dari backend"):
        _ambil.clear()
    try:
        data = _ambil(k.url, k.kunci, k.token, k.label, k.timeout)
    except C.ApiError as e:
        if e.jenis == "autentikasi" and U.mode() == "manajemen":  # token kedaluwarsa/ditolak: wajib masuk lagi
            st.session_state.pop("_token", None)
            st.session_state.pop("_user", None)
            st.rerun()
        st.error(f"{PESAN[e.jenis]} Detail: {e}")
        return

    peta = A.peta_bahan(data["barang"], U.referensi()["katalog"])
    beli, tolak = A.pembelian_dari_barang_masuk(data["barang_masuk"], peta, k.label)
    st.caption(f"Diambil {data['diambil_pada']} UTC dari {data['sumber']} (cache 60 detik). "
               f"{len(data['barang'])} bahan, {len(data['pesanan'])} pesanan, {len(data['barang_masuk'])} penerimaan barang.")
    if beli.empty:
        st.info("Backend belum punya penerimaan barang. Catat penerimaan di aplikasi Logistik, lalu muat ulang.")
        return
    r = A.ringkasan_pembelian(beli)
    c = st.columns(4)
    c[0].metric("Pengeluaran tercatat", U.rupiah(r["total_pengeluaran_tercatat_idr"]))
    c[1].metric("Item pembelian", U.angka(r["item_terbeli"]))
    c[2].metric("Cakupan harga", U.persen(r["cakupan_harga_pct"]))
    c[3].metric("Satuan belum bisa dibakukan", U.angka((~beli["satuan_dipetakan"]).sum()))
    if r["item_terbeli_tanpa_harga"]:
        st.warning(f"{r['item_terbeli_tanpa_harga']} item belum punya harga (backend menyimpannya sebagai 0). "
                   "Total di atas adalah batas bawah, bukan total sebenarnya.")
    total_backend = sum(m.get("total_biaya") or 0 for m in data["barang_masuk"])
    st.caption(f"Rekonsiliasi: total_biaya yang dihitung backend {U.rupiah(total_backend)}; hitung ulang DS dari baris item "
               f"{U.rupiah(r['total_pengeluaran_tercatat_idr'])}. "
               + ("Sama." if abs(total_backend - (r['total_pengeluaran_tercatat_idr'] or 0)) < 0.5 else "BERBEDA, periksa data."))

    ag = A.agregat_pembelian(beli)
    kiri, kanan = st.columns(2)
    with kiri:
        st.subheader("Per bulan")
        U.batang(ag["per_bulan"], "bulan", "Bulan")
    with kanan:
        st.subheader("Per toko")
        U.batang(ag["per_toko"], "nama_toko", "Toko", mendatar=True)
    st.subheader("Per bahan")
    st.dataframe(ag["per_bahan"], hide_index=True, width="stretch")

    with st.expander("Item pembelian (setelah pemetaan satuan)"):
        st.dataframe(beli.drop(columns=["label_data"]), hide_index=True, width="stretch")
    if not tolak.empty:
        st.warning(f"{len(tolak)} baris ditolak karena jumlah tidak sah. Tidak dihitung.")
        st.dataframe(tolak, hide_index=True, width="stretch")
    with st.expander("Yang belum bisa dihitung dari API saat ini"):
        st.markdown("Pemenuhan permintaan, urgensi, dan waktu permintaan belum bisa dihitung karena API belum menyimpan "
                    "tautan pembelian ke item pesanan. Rinciannya:")
        st.dataframe(pd.DataFrame(A.GAP_SKEMA), hide_index=True, width="stretch")
