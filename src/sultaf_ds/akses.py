"""Mode akses dashboard. Dipilih lewat environment ``SULTAF_MODE`` (di Streamlit Cloud: Secrets).

* ``publik`` (BAWAAN, juga bila kosong atau salah ketik): demo penilaian. Hanya data simulasi; tanpa halaman backend
  walaupun ``SULTAF_API_URL`` terisi; unggahan hanya berjenis "uji/simulasi" dan tersimpan di folder sementara per sesi
  (tidak terlihat oleh pengunjung lain); tidak ada kredensial backend yang dibaca.
* ``lokal``: pengembangan di komputer sendiri/Docker lokal. Perilaku lama: ledger bersama di disk, unggahan data lapangan,
  halaman backend memakai kunci layanan dari environment. Tanpa login: jangan buka ke jaringan umum.
* ``manajemen``: operasional. Wajib masuk memakai akun backend berperan MANAJEMEN (backend yang menegakkan kata sandi, kunci
  akun setelah 5 kali gagal, dan masa berlaku token 8 jam). Dashboard memakai token milik pengguna itu, bukan kunci statis.

Nilai tidak dikenal diperlakukan sebagai ``publik`` (gagal ke sisi paling ketat).
"""

from __future__ import annotations

import os

PUBLIK, LOKAL, MANAJEMEN = "publik", "lokal", "manajemen"
PERAN_DIIZINKAN = "MANAJEMEN"


def mode_dari_env(env: dict | None = None) -> str:
    e = os.environ if env is None else env
    nilai = (e.get("SULTAF_MODE") or "").strip().lower()
    return nilai if nilai in (LOKAL, MANAJEMEN) else PUBLIK
