"""Gerbang akses dashboard. Mode ditentukan ``sultaf_ds.akses`` (lihat docstring-nya)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sultaf_ds import akses as A  # noqa: E402
from sultaf_ds import api_client as C  # noqa: E402

MODE = A.mode_dari_env


def gerbang() -> bool:
    """True bila pengunjung boleh melihat dashboard. Mode manajemen: tampilkan formulir login dan hentikan bila belum masuk."""
    if MODE() != A.MANAJEMEN:
        return True
    if st.session_state.get("_token"):
        return True
    st.title("Dashboard manajemen Sultaf")
    st.info("Akses terbatas. Masuk dengan akun aplikasi Sultaf berperan MANAJEMEN.")
    url = (os.environ.get("SULTAF_API_URL") or "").strip()
    if not url:
        st.error("Mode manajemen belum dikonfigurasi: SULTAF_API_URL kosong. Dashboard tidak menampilkan data apa pun.")
        return False
    with st.form("masuk"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        kirim = st.form_submit_button("Masuk", type="primary")
    if kirim:
        try:
            token, user = C.masuk(url, username, password, peran_wajib=A.PERAN_DIIZINKAN)
        except C.ApiError as e:
            st.error(str(e))
        else:
            st.session_state["_token"], st.session_state["_user"] = token, user
            st.rerun()
    return False


def tombol_keluar() -> None:
    if MODE() == A.MANAJEMEN and st.session_state.get("_token"):
        u = st.session_state.get("_user") or {}
        st.sidebar.caption(f"Masuk sebagai {u.get('nama') or u.get('username')} ({u.get('role')})")
        if st.sidebar.button("Keluar"):
            for k in ("_token", "_user"):
                st.session_state.pop(k, None)
            st.cache_data.clear()
            st.rerun()
