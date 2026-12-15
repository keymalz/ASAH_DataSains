"""Dashboard DS Sultaf (FR-16, FR-18). Jalankan dari akar repo sultaf-data-science:

    .venv\\Scripts\\python -m streamlit run dashboard\\app.py

Satu filter global (tanggal, kategori, bahan, status, urgensi, supplier) berlaku di semua halaman.
Semua angka dihitung oleh paket ``sultaf_ds``; berkas di folder ini hanya menampilkan.
Variabel ``SULTAF_API_URL``/``SULTAF_API_KEY`` mengaktifkan halaman 'Data backend' (lihat api_client).
Variabel lingkungan ``SULTAF_HALAMAN_AWAL`` (url_path halaman) hanya dipakai tes untuk membuka halaman tertentu.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st

AKAR = Path(__file__).resolve().parent
sys.path.insert(0, str(AKAR))

import akses  # noqa: E402
import umum as U  # noqa: E402
from halaman import ai, backend, bahan, mutu, perbarui, prakiraan, ringkasan, supplier  # noqa: E402

MODE = U.mode()
st.set_page_config(page_title={"publik": "Dashboard DS Sultaf (demo simulasi)", "lokal": "Dashboard DS Sultaf (lokal)",
                               "manajemen": "Dashboard manajemen Sultaf"}[MODE], layout="wide")
if not akses.gerbang():  # mode manajemen: tanpa login, tidak ada data yang dimuat atau ditampilkan
    st.stop()
U.bersihkan_sesi_lama()

HALAMAN = [
    ("ringkasan", "Ringkasan Belanja", ringkasan),
    ("bahan", "Analitik Bahan", bahan),
    ("supplier", "Analitik Supplier", supplier),
    ("ai", "Hasil Model AI", ai),
    ("prakiraan", "Prakiraan & Rekomendasi", prakiraan),
    ("mutu", "Mutu Data & Metodologi", mutu),
    ("perbarui", "Perbarui data", perbarui),
]
# Halaman backend: hanya mode lokal/manajemen DAN SULTAF_API_URL terisi. Mode publik tidak pernah membacanya.
if MODE != "publik" and os.environ.get("SULTAF_API_URL", "").strip():
    HALAMAN.insert(5, ("backend", "Data backend", backend))
awal = os.environ.get("SULTAF_HALAMAN_AWAL", "ringkasan")

st.title("Dashboard belanja bahan - Sultaf (demo DS)")
akses.tombol_keluar()
if MODE == "publik":
    st.info("Demo publik untuk penilaian: seluruh data adalah simulasi buatan tim, bukan data Sultaf. "
            "Tidak terhubung ke backend atau data operasional. Unggahan hanya untuk uji, tersimpan sementara di sesi ini "
            "dan tidak terlihat pengunjung lain.")
sumber = st.sidebar.selectbox("Sumber data", U.sumber_tersedia(), key="sumber")
if sumber == "Unggahan: data lapangan":
    st.warning("Data unggahan berlabel lapangan. Belum diverifikasi oleh tim DS.")
else:
    st.warning("DATA SIMULASI / UJI. Bukan data operasional atau keuangan Sultaf Restaurant.")

st.session_state["_pilihan"] = U.sidebar_filter(sumber, U.muat(sumber))
pg = st.navigation([st.Page(m.tampilkan, title=judul, url_path=url, default=(url == awal))
                    for url, judul, m in HALAMAN])
pg.run()
