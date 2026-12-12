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

import umum as U  # noqa: E402
from halaman import backend, bahan, mutu, perbarui, prakiraan, ringkasan, supplier  # noqa: E402

st.set_page_config(page_title="Dashboard DS Sultaf (lokal)", layout="wide")

HALAMAN = [
    ("ringkasan", "Ringkasan Belanja", ringkasan),
    ("bahan", "Analitik Bahan", bahan),
    ("supplier", "Analitik Supplier", supplier),
    ("prakiraan", "Prakiraan & Rekomendasi", prakiraan),
    ("mutu", "Mutu Data & Metodologi", mutu),
    ("perbarui", "Perbarui data", perbarui),
]
if os.environ.get("SULTAF_API_URL", "").strip():  # halaman backend hanya muncul bila diaktifkan lewat environment
    HALAMAN.insert(5, ("backend", "Data backend", backend))
awal = os.environ.get("SULTAF_HALAMAN_AWAL", "ringkasan")

st.title("Dashboard belanja bahan - Sultaf (demo DS)")
sumber = st.sidebar.selectbox("Sumber data", list(U.SUMBER), key="sumber")
if sumber == "Unggahan: data lapangan":
    st.warning("Data unggahan berlabel lapangan. Belum diverifikasi oleh tim DS.")
else:
    st.warning("DATA SIMULASI / UJI. Bukan data operasional atau keuangan Sultaf Restaurant.")

st.session_state["_pilihan"] = U.sidebar_filter(sumber, U.muat(sumber))
pg = st.navigation([st.Page(m.tampilkan, title=judul, url_path=url, default=(url == awal))
                    for url, judul, m in HALAMAN])
pg.run()
