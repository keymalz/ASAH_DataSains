"""Prakiraan & Rekomendasi: estimasi permintaan belanja minggu depan dan bukti pemilihan metodenya."""

import json

import altair as alt
import pandas as pd
import streamlit as st

import umum as U
from sultaf_ds import forecasting as F
from sultaf_ds import insight

STATUS_TEKS = {F.STATUS_OK: "ada estimasi", F.STATUS_KURANG: "riwayat kurang dari 4 minggu",
               F.STATUS_TANPA_RIWAYAT: "tidak pernah diminta di histori"}


@st.cache_data
def tabel_estimasi() -> pd.DataFrame:
    return F.prediksi_mingguan(U.FORECAST_DATA, U.referensi()["katalog"])


@st.cache_data
def riwayat_mingguan() -> pd.DataFrame:
    d = pd.read_csv(U.FORECAST_DATA, parse_dates=["minggu"])
    return d[d["minggu_lengkap"].astype(bool)]


def _pilihan() -> dict | None:
    p = U.FORECAST_LAPORAN / "pemilihan_metode.json"
    return json.loads(p.read_text("utf-8")) if p.exists() else None


def tampilkan() -> None:
    st.warning("Estimasi PERMINTAAN belanja per minggu dari data SIMULASI. Bukan prediksi stok habis dan bukan "
               "keputusan pembelian otomatis; keputusan akhir tetap di manusia.")
    p = U.pilihan_aktif()
    tabel = tabel_estimasi()
    if p is not None:
        if p.kategori:
            tabel = tabel[tabel["id_bahan"].isin(U.referensi()["katalog"].query("kategori in @p.kategori")["id_bahan"])]
        if p.bahan:
            tabel = tabel[tabel["id_bahan"].isin(p.bahan)]
        st.caption("Filter kategori dan bahan berlaku di sini. Filter tanggal, status, urgensi, dan supplier tidak "
                   "berlaku karena estimasi memakai seluruh histori mingguan.")
    if tabel.empty:
        st.info("Tidak ada bahan pada filter ini.")
        return

    ok = tabel[tabel["status"] == F.STATUS_OK]
    st.subheader(f"Estimasi minggu {tabel['minggu_target'].iloc[0]}")
    st.caption("Metode: rata-rata 4 minggu lengkap terakhir. Rentang adalah nilai minimum-maksimum 4 minggu itu, "
               "bukan interval kepercayaan.")
    hist = riwayat_mingguan()
    rentang = hist.sort_values("minggu").groupby("id_bahan").tail(4).groupby("id_bahan")["target_kuantitas_diminta"] \
        .agg(["min", "max"])
    tampil = tabel.assign(
        rentang_4_minggu=tabel["id_bahan"].map(
            lambda i: f"{rentang.loc[i, 'min']:,.0f} - {rentang.loc[i, 'max']:,.0f}".replace(",", ".")
            if i in rentang.index and tabel.set_index('id_bahan').loc[i, 'status'] == F.STATUS_OK else "-"),
        keterangan=tabel["status"].map(STATUS_TEKS))
    st.dataframe(tampil[["id_bahan", "nama_bahan", "estimasi_kuantitas", "satuan", "rentang_4_minggu", "keterangan"]]
                 .rename(columns={"estimasi_kuantitas": "estimasi", "rentang_4_minggu": "rentang 4 minggu terakhir"}),
                 hide_index=True, width="stretch")
    kurang = tabel[tabel["status"] != F.STATUS_OK]
    if len(kurang):
        st.info(f"{len(kurang)} bahan tidak diberi estimasi: {', '.join(kurang['nama_bahan'])}. "
                "Angka tidak diisi nol karena nol berarti 'tidak diminta', bukan 'tidak diketahui'.")

    if not ok.empty:
        info = ok.set_index("id_bahan")[["nama_bahan"]].sort_values("nama_bahan")
        idb = U.pilih_bahan("Lihat riwayat satu bahan", info, "prak-bahan")
        h = hist[hist["id_bahan"] == idb]
        satuan = ok.set_index("id_bahan").loc[idb, "satuan"]
        garis = alt.Chart(h).mark_line(point=True, color=U.WARNA).encode(
            x=alt.X("minggu:T", title=None), y=alt.Y("target_kuantitas_diminta:Q", title=f"Diminta per minggu ({satuan})"),
            tooltip=["minggu:T", "target_kuantitas_diminta:Q"])
        est = pd.DataFrame({"minggu": [pd.Timestamp(ok.set_index("id_bahan").loc[idb, "minggu_target"])],
                            "estimasi": [ok.set_index("id_bahan").loc[idb, "estimasi_kuantitas"]]})
        titik = alt.Chart(est).mark_point(size=140, filled=True, color="#d6572a").encode(
            x="minggu:T", y="estimasi:Q", tooltip=["minggu:T", "estimasi:Q"])
        st.altair_chart(garis + titik, width="stretch")
        st.caption("Garis biru = permintaan mingguan di histori simulasi. Titik oranye = estimasi minggu depan.")

    st.subheader("Rekomendasi")
    pil = _pilihan()
    U.blok_insight([insight.prakiraan(tabel, pil, "DATA SIMULASI")])
    st.markdown("- Bandingkan estimasi dengan draf belanja koki; selisih besar layak ditanyakan, bukan otomatis diikuti.\n"
                "- Untuk bahan tanpa estimasi, susun draf secara manual.")

    st.subheader("Bukti pemilihan metode")
    if pil is None:
        st.info("Hasil evaluasi belum dibuat. Jalankan scripts/evaluasi_forecast.py.")
        return
    st.markdown(f"**{pil['aturan_pemilihan']}.** Test (20% minggu terakhir) tidak dipakai untuk memilih.")
    nama = F.NAMA_PREDIKTOR
    val = pd.DataFrame({"metode": [nama[k] for k in pil["rata_validasi"]],
                        "rata-rata median MAE relatif (validasi)": list(pil["rata_validasi"].values())}).sort_values(
        "rata-rata median MAE relatif (validasi)")
    st.dataframe(val, hide_index=True, width="stretch")
    metrik = pd.read_csv(U.FORECAST_LAPORAN / "metrik_test.csv")
    pivot = metrik.pivot(index="nama_prediktor", columns="satuan_baku", values="MAE").round(1)
    st.markdown("**MAE di data test per satuan** (makin kecil makin baik; satuan berbeda tidak boleh dijumlah):")
    st.dataframe(pivot, width="stretch")
    st.caption("Pemenang MAE pada data test berbeda per satuan (Decision Tree di gram dan lembar, \"sama dengan minggu lalu\" di butir, "
               "rata-rata 4 minggu di ml) dan selisihnya kecil atau berasal dari sekitar 11 baris. Metode dipilih dari validasi bergulir, "
               "bukan dari test. Tidak ada model machine learning yang dipasang di aplikasi.")
