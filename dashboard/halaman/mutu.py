"""Mutu Data & Metodologi: asal data, rekonsiliasi baris, definisi KPI, batasan."""

import json

import pandas as pd
import streamlit as st

import umum as U
from sultaf_ds import kpi


def tampilkan() -> None:
    st.warning("Seluruh angka di dashboard ini berasal dari data SINTETIS dan SIMULASI. Bukan kondisi bisnis "
               "Sultaf Restaurant, dan bukan bukti penghematan atau akurasi lapangan.")
    qa_path = U.ROOT / "reports" / "qa_summary.json"
    if qa_path.exists():
        qa = json.loads(qa_path.read_text("utf-8"))
        st.subheader("Asal data")
        st.markdown(f"Berkas mentah: `{qa['input']['file']}` (sha256 `{qa['input']['sha256'][:16]}...`). "
                    "Berkas mentah tidak pernah diubah; semua pembersihan terjadi di salinan terproses.")
        mentah = pd.Series(qa["input"]["baris_mentah_per_sheet"], name="baris mentah").rename_axis("sheet").reset_index()
        keluar = pd.Series(qa["output_baris"], name="baris terproses").rename_axis("tabel").reset_index()
        kiri, kanan = st.columns(2)
        kiri.dataframe(mentah, hide_index=True, width="stretch")
        kanan.dataframe(keluar, hide_index=True, width="stretch")
        st.caption("Selisih baris mentah dan terproses dijelaskan di reports/qa_report.md (duplikat, baris kosong, "
                   "baris yang ditolak).")
    ref = U.referensi()
    sim = U.simulasi()
    tanpa = ref["katalog"][~ref["katalog"]["id_bahan"].isin(sim["id_bahan"])]
    st.subheader("Cakupan bahan")
    st.markdown(f"Katalog memuat **{len(ref['katalog'])}** bahan; **{sim['id_bahan'].nunique()}** muncul di histori "
                f"simulasi. **{len(tanpa)}** bahan tidak pernah diminta di simulasi, sehingga tidak punya estimasi "
                "permintaan: " + ", ".join(tanpa["nama_bahan"]) + ". Ini apa adanya; tidak ada riwayat yang dikarang.")

    st.subheader("Definisi KPI")
    st.dataframe(pd.DataFrame({"KPI": list(kpi.DEFINISI), "Definisi": list(kpi.DEFINISI.values())}),
                 hide_index=True, width="stretch")

    st.subheader("Batasan")
    st.markdown(
        "- Harga penawaran supplier (data penawaran) **bukan** pengeluaran aktual; pengeluaran hanya dari harga aktual item terbeli.\n"
        "- Item terbeli tanpa harga tidak dihitung Rp0; total pengeluaran adalah batas bawah.\n"
        "- Status ketersediaan toko adalah klaim di data penawaran, bukan stok saat belanja.\n"
        "- Konversi satuan tebakan (misalnya telur kg ke butir, roti pita pak ke lembar) ditolak supervisor dan tidak dipakai.\n"
        "- Data lapangan Sultaf belum ada; tidak ada klaim penghematan, pengurangan waktu, atau nol stok habis.\n"
        "- Estimasi permintaan = rata-rata 4 minggu; model machine learning tidak dipasang karena tidak mengalahkannya pada validasi.")
