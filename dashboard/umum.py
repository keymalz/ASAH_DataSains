"""Bagian bersama semua halaman dashboard: muat data, filter global, format angka, blok insight.

Semua angka berasal dari ``sultaf_ds`` (``kpi``, ``dashboard_data``, ``keputusan``, ``insight``, ``forecasting``);
berkas di folder ``dashboard`` hanya menampilkan.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
import uuid
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds import akses as AK  # noqa: E402
from sultaf_ds import dashboard_data as D  # noqa: E402
from sultaf_ds import item_import as I  # noqa: E402

SESI_ROOT = Path(tempfile.gettempdir()) / "sultaf_sesi"
SESI_UMUR_MAKS_DETIK = 3600


def mode() -> str:
    return AK.mode_dari_env()


def bersihkan_sesi_lama() -> None:
    """Hapus folder unggahan sesi publik yang lebih tua dari satu jam (upaya terbaik, tanpa galat)."""
    if not SESI_ROOT.exists():
        return
    batas = time.time() - SESI_UMUR_MAKS_DETIK
    for d in SESI_ROOT.iterdir():
        try:
            if d.is_dir() and d.stat().st_mtime < batas:
                shutil.rmtree(d, ignore_errors=True)
        except OSError:
            pass


def ledger() -> dict[bool, Path]:
    """Lokasi ledger unggahan. Dibaca tiap dipanggil agar SULTAF_LEDGER_DIR yang berubah langsung berlaku.

    Mode publik tanpa SULTAF_LEDGER_DIR: folder sementara milik sesi ini saja (id acak tidak pernah ditampilkan),
    jadi pengunjung lain tidak melihat atau menimpa unggahan ini.
    """
    if "SULTAF_LEDGER_DIR" in os.environ:
        d = Path(os.environ["SULTAF_LEDGER_DIR"])
    elif mode() == AK.PUBLIK:
        sid = st.session_state.setdefault("_sid", uuid.uuid4().hex)
        d = SESI_ROOT / sid
    else:
        d = ROOT / "data" / "client_batches"
    return {True: d / "ledger_item_uji.csv", False: d / "ledger_item_lapangan.csv"}


SIMULASI = "Histori simulasi (demo)"
SUMBER = {SIMULASI: None, "Unggahan: uji/simulasi": True, "Unggahan: data lapangan": False}


def sumber_tersedia() -> list[str]:
    """Mode publik tidak menerima data berlabel lapangan: demo penilaian hanya untuk data simulasi/uji."""
    return [s for s in SUMBER if not (mode() == AK.PUBLIK and s == "Unggahan: data lapangan")]
WARNA = "#2a78d6"
STATUS_URUT = ["TERBELI_PENUH", "TERBELI_SEBAGIAN", "GAGAL", "PENDING"]
FORECAST_DATA = ROOT / "outputs" / "fr09" / "fr09_kuantitas_mingguan.csv"
FORECAST_LAPORAN = ROOT / "reports" / "forecast"


@st.cache_data
def referensi() -> dict:
    return D.muat_referensi(ROOT)


@st.cache_data
def simulasi() -> pd.DataFrame:
    return D.muat_simulasi(ROOT)


def muat(sumber: str) -> pd.DataFrame | None:
    if sumber == SIMULASI:
        return simulasi()
    path = ledger()[SUMBER[sumber]]
    if not path.exists():
        return None
    return D.siapkan(I.item_aktif(path, referensi()["katalog"]))


def label_sumber(sumber: str) -> str:
    return "DATA LAPANGAN (belum diverifikasi DS)" if sumber == "Unggahan: data lapangan" else "DATA SIMULASI / UJI"


def rupiah(v) -> str:
    return "Tidak diketahui" if v is None or pd.isna(v) else "Rp" + f"{v:,.0f}".replace(",", ".")


def persen(v) -> str:
    return "-" if v is None or pd.isna(v) else f"{v:.1f}%".replace(".", ",")


def angka(v) -> str:
    return f"{int(v):,}".replace(",", ".")


def batang(df: pd.DataFrame, kolom: str, judul: str, mendatar: bool = False) -> None:
    d = df.dropna(subset=["total_pengeluaran_tercatat_idr"])
    if d.empty:
        st.info("Belum ada pembelian berharga untuk digambar.")
        return
    kategori = alt.Y(f"{kolom}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220)) if mendatar else \
        alt.X(f"{kolom}:O", title=None, axis=alt.Axis(labelAngle=-45))
    d = d.assign(juta=d["total_pengeluaran_tercatat_idr"] / 1e6)  # "M" di sumbu bisa terbaca miliar
    nilai = (alt.X if mendatar else alt.Y)("juta:Q", title="Rp juta (tercatat)")
    chart = alt.Chart(d).mark_bar(color=WARNA, cornerRadiusEnd=4).encode(
        tooltip=[alt.Tooltip(f"{kolom}:N", title=judul),
                 alt.Tooltip("total_pengeluaran_tercatat_idr:Q", title="Rp tercatat", format=",.0f"),
                 alt.Tooltip("item_terbeli:Q", title="Item terbeli"),
                 alt.Tooltip("cakupan_harga_pct:Q", title="Cakupan harga %")],
        **({"y": kategori, "x": nilai} if mendatar else {"x": kategori, "y": nilai}))
    st.altair_chart(chart, width="stretch")


def pilih_bahan(judul: str, info: pd.DataFrame, kunci: str) -> str:
    """Selectbox bahan; kembalikan id_bahan."""
    label = {f"{nama} ({i})": i for i, nama in info["nama_bahan"].items()}
    return label[st.selectbox(judul, list(label), key=kunci)]


class Pilihan:
    """Hasil filter global: item tersaring + nilai tiap filter."""

    def __init__(self, sumber, semua, items, mulai, selesai, kategori, bahan, status, urgensi, toko):
        self.sumber, self.semua, self.items = sumber, semua, items
        self.mulai, self.selesai = mulai, selesai
        self.kategori, self.bahan, self.status, self.urgensi, self.toko = kategori, bahan, status, urgensi, toko

    @property
    def label(self) -> str:
        return label_sumber(self.sumber)

    def ringkas(self) -> str:
        aktif = [n for n, v in [("kategori", self.kategori), ("bahan", self.bahan), ("status", self.status),
                                ("urgensi", self.urgensi), ("supplier", self.toko)] if v]
        return f"{self.mulai:%d/%m/%Y} - {self.selesai:%d/%m/%Y}" + (f"; filter aktif: {', '.join(aktif)}" if aktif else "")


def sidebar_filter(sumber: str, data: pd.DataFrame | None) -> Pilihan | None:
    """Render filter global di sidebar dan kembalikan ``Pilihan``; None bila belum ada data / tanggal akhir."""
    if data is None or data.empty:
        return None
    ref = referensi()
    awal, akhir = data["waktu_permintaan"].min().date(), data["waktu_permintaan"].max().date()
    nama = ref["katalog"].set_index("id_bahan")["nama_bahan"]
    toko_nama = ref["toko"].set_index("id_toko")["nama_toko"]
    toko_ada = sorted(data["id_toko_aktual"].dropna().unique(), key=lambda i: toko_nama.get(i, i))
    urgensi_ada = sorted(data["urgensi"].dropna().unique())
    with st.sidebar:
        st.header("Filter")
        rentang = st.date_input("Tanggal permintaan", (awal, akhir), min_value=awal, max_value=akhir,
                                key=f"tgl-{sumber}-{awal}-{akhir}")
        kategori = st.multiselect("Kategori", sorted(data["kategori"].dropna().unique()), key=f"kat-{sumber}")
        bahan = st.multiselect("Bahan", sorted(data["id_bahan"].unique(), key=lambda i: nama.get(i, i)),
                               format_func=lambda i: f"{nama.get(i, i)} ({i})", key=f"bhn-{sumber}")
        status = st.multiselect("Status item", [s for s in STATUS_URUT if s in set(data["status"])],
                                key=f"sts-{sumber}")
        urg = st.multiselect("Urgensi", urgensi_ada, key=f"urg-{sumber}") if urgensi_ada else []
        toko = st.multiselect("Supplier (tempat dibeli)", [D.TANPA_TOKO, *toko_ada],
                              format_func=lambda i: i if i == D.TANPA_TOKO else f"{toko_nama.get(i, i)} ({i})",
                              key=f"tko-{sumber}")
        st.caption("Kosong = semua. Memilih supplier menyingkirkan item GAGAL/PENDING (tidak punya toko beli), "
                   "kecuali memilih \"(toko tidak dicatat)\".")
    if len(rentang) != 2:
        return None
    mulai, selesai = rentang
    items = D.saring(data, mulai, selesai, kategori, bahan, status, urg, toko)
    return Pilihan(sumber, data, items, mulai, selesai, kategori, bahan, status, urg, toko)


def pilihan_aktif() -> Pilihan | None:
    return st.session_state.get("_pilihan")


def butuh_data() -> Pilihan | None:
    """Pesan standar bila data/filter kosong; ``None`` berarti halaman berhenti."""
    p = pilihan_aktif()
    if p is None:
        sumber = st.session_state.get("sumber", SIMULASI)
        if muat(sumber) is None or muat(sumber).empty:
            st.info("Sumber ini belum punya data. Unggah file di halaman 'Perbarui data'.")
        else:
            st.info("Pilih tanggal akhir.")
        return None
    if p.items.empty:
        st.info("Tidak ada item pada filter ini. Longgarkan rentang tanggal atau filter lainnya.")
        return None
    return p


def blok_insight(daftar: list[dict]) -> None:
    for x in daftar:
        with st.container(border=True):
            st.markdown(f"**{x['pertanyaan']}**")
            st.caption(x["label"])
            if x["bukti"]:
                st.markdown("**Bukti**\n" + "".join(f"\n- {b}" for b in x["bukti"]))
            st.markdown(f"**Interpretasi** - {x['interpretasi']}")
            if x["rekomendasi"]:
                st.markdown("**Rekomendasi**\n" + "".join(f"\n- {r}" for r in x["rekomendasi"]))
            st.markdown("**Batasan**\n" + "".join(f"\n- {b}" for b in x["batasan"]))
