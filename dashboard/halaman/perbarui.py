"""Perbarui data: unggah CSV item belanja sebagai pratinjau terisolasi; tidak menyentuh database produksi."""

import pandas as pd
import streamlit as st

import umum as U
from sultaf_ds import item_import as I


def tampilkan() -> None:
    ref = U.referensi()
    publik = U.mode() == "publik"
    st.write("Unggah CSV **item belanja** (satu baris per item). Diperiksa dulu, baru diterapkan. "
             + ("Di demo publik, unggahan hanya untuk uji: tersimpan sementara di sesi ini, tidak terlihat pengunjung lain, "
                "dan dihapus otomatis. " if publik else "Data tersimpan hanya di komputer ini. ")
             + "CSV harga penawaran bukan untuk halaman ini.")
    st.download_button("Unduh template CSV (header saja)", ",".join(I.ISI) + "\n", "template_item_belanja.csv",
                       "text/csv")
    # Streamlit membuang state widget saat pengguna pindah halaman; simpan di kunci biasa dan pulihkan.
    pilihan = ["Uji / simulasi"] if publik else ["Uji / simulasi", "Data lapangan"]
    simpan = st.session_state.get("_unggah_jenis")
    jenis = st.radio("Jenis data file ini", pilihan, horizontal=True,
                     index=pilihan.index(simpan) if simpan in pilihan else None, key="unggah-jenis")
    asal = st.text_input("Asal data (wajib)", value=st.session_state.get("_unggah_asal", ""), key="unggah-asal",
                         placeholder="contoh: skenario uji 8 Des / rekap dari admin")
    st.session_state["_unggah_jenis"], st.session_state["_unggah_asal"] = jenis, asal
    berkas = st.file_uploader("File CSV", type="csv")
    if "pesan" in st.session_state:
        st.success(st.session_state.pop("pesan"))
    if berkas is None or jenis is None or not asal.strip():
        st.info("Isi jenis data, asal data, dan pilih file untuk melihat ringkasan validasi.")
    else:
        uji = jenis == "Uji / simulasi"
        arg = (berkas.getvalue(), berkas.name, U.ledger()[uji], ref["katalog"], ref["toko"], asal, uji)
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
    ada = [pd.read_csv(p) for p in U.ledger().values() if p.exists()]
    if not ada:
        st.caption("Belum ada batch.")
        return
    led = pd.concat(ada, ignore_index=True)
    st.dataframe(led.groupby(["batch_id", "sumber_data", "is_simulasi", "diimpor_pada"], as_index=False)
                 .agg(baris=("request_item_id", "size"), masih_aktif=("aktif", "sum")),
                 hide_index=True, width="stretch")
