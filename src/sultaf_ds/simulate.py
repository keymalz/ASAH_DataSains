"""Histori belanja SIMULASI: satu baris per item permintaan belanja.

Data ini dibuat karena belum ada histori transaksi pembelian Sultaf. Semua
baris berlabel simulasi. "Aktual" di nama kolom berarti nilai realisasi DALAM
SKENARIO, bukan transaksi nyata. Jalankan ulang dengan seed yang sama ->
hasil identik.

Asumsi skenario (lihat juga ASUMSI di bawah, ikut ditulis ke laporan):
* Permintaan dibuat Senin, Rabu, Jumat, dan Kamis dengan peluang 50%
  (≈3,5 kali/minggu, sesuai wawancara "3-4 kali seminggu").
* Tiap permintaan berisi 2-4 menu; kebutuhan bahan = komposisi resep x porsi.
* Pembelian: satu toko per item (skenario demo pertama). Toko dipilih dari
  penawaran minggu itu yang berstatus tersedia/terbatas.
* Harga realisasi = harga penawaran per satuan baku x noise ±3%. Bila
  konversi satuan tidak sah (telur, roti pita) atau harga penawaran kosong,
  harga realisasi kosong. 7% item terbeli sengaja tanpa harga (nota hilang).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

SEED = 20261204
SOURCE = f"SIMULASI_v1 (seed {SEED}) - data demo, bukan transaksi Sultaf"
START, END = pd.Timestamp("2025-12-01"), pd.Timestamp("2026-11-30")
RAMADAN = (pd.Timestamp("2026-02-18"), pd.Timestamp("2026-03-19"))
IDUL_ADHA = (pd.Timestamp("2026-05-20"), pd.Timestamp("2026-05-27"))

ASUMSI = {
    "periode": f"{START.date()} s.d. {END.date()} (sama dengan periode riwayat penawaran)",
    "hari_permintaan": "Senin, Rabu, Jumat selalu; Kamis peluang 50%",
    "menu_per_permintaan": "2-4 menu, porsi 20-50 (Jumat/Sabtu x1,3; Ramadan x1,2; minggu Idul Adha menu kambing x1,3)",
    "pembulatan_kuantitas": ">=1000 g/ml dibulatkan ke atas kelipatan 100; <1000 kelipatan 10; satuan hitung dibulatkan ke atas",
    "urgensi": "urgent peluang 15%, 35% bila permintaan Jumat",
    "pemilihan_toko": "60% toko termurah yang tersedia/terbatas, 40% acak di antara kandidat",
    "hasil_di_toko_tersedia": "penuh 93%, sebagian 4%, gagal 3%",
    "hasil_di_toko_terbatas": "penuh 40%, sebagian 45%, gagal 15%",
    "hasil_tanpa_info_stok": "penuh 70%, sebagian 10%, gagal 20%",
    "rempah_impor_spesifikasi": "2% gagal karena spesifikasi tidak sesuai",
    "porsi_terbeli_sebagian": "30%-85% dari kuantitas diminta",
    "harga_realisasi": "harga penawaran per satuan baku x lognormal(0; 0,03)",
    "harga_belum_dicatat": "7% item terbeli tanpa harga; harga juga kosong bila konversi satuan tidak sah",
    "status_pending": "permintaan pada tanggal terakhir periode belum dibelanjakan (PENDING)",
    "satu_toko_per_item": "ya (skenario demo pertama); multi-toko belum didukung repo",
}

STATUS_PENUH, STATUS_SEBAGIAN, STATUS_GAGAL, STATUS_PENDING = (
    "TERBELI_PENUH", "TERBELI_SEBAGIAN", "GAGAL", "PENDING")


def _round_qty(q: float, unit: str) -> float:
    if unit in ("g", "ml"):
        step = 100 if q >= 1000 else 10
        return float(math.ceil(q / step) * step)
    return float(math.ceil(q))


def _request_days(rng: np.random.Generator) -> list[pd.Timestamp]:
    days = []
    for day in pd.date_range(START, END, freq="D"):
        if day.weekday() in (0, 2, 4) or (day.weekday() == 3 and rng.random() < 0.5):
            days.append(day)
    return days


def simulate(katalog: pd.DataFrame, resep: pd.DataFrame, komposisi: pd.DataFrame,
             riwayat: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    kat = katalog.set_index("id_bahan")
    comp = komposisi.dropna(subset=["jumlah_untuk_porsi_dasar"])
    porsi = resep.set_index("recipe_id")["porsi_dasar"]
    menus = resep["recipe_id"].tolist()
    weights = np.array([3.0 if n.startswith("Nasi") else 1.0 for n in resep["nama_menu"]])
    weights /= weights.sum()
    kambing = set(resep.loc[resep["nama_menu"].str.contains("Kambing"), "recipe_id"])

    offers = riwayat[~riwayat["flag_outlier_harga"].astype(bool)].copy()
    offers["tanggal_harga"] = pd.to_datetime(offers["tanggal_harga"])
    weeks = np.array(sorted(offers["tanggal_harga"].unique()))
    by_week = {w: g for w, g in offers.groupby("tanggal_harga")}

    rows = []
    for n_req, day in enumerate(_request_days(rng), start=1):
        request_id = f"REQ-{day:%Y%m%d}-{n_req:03d}"
        ts = day + pd.Timedelta(hours=float(rng.uniform(6, 9)))
        friday = day.weekday() == 4
        mult = (1.3 if day.weekday() in (4, 5) else 1.0) * (1.2 if RAMADAN[0] <= day <= RAMADAN[1] else 1.0)
        chosen = rng.choice(menus, size=int(rng.integers(2, 5)), replace=False, p=weights)
        need: dict[str, float] = {}
        for rid in chosen:
            m = mult * (1.3 if (rid in kambing and IDUL_ADHA[0] <= day <= IDUL_ADHA[1]) else 1.0)
            portions = int(round(rng.integers(20, 51) * m))
            for c in comp[comp["recipe_id"] == rid].itertuples():
                need[c.id_bahan] = need.get(c.id_bahan, 0.0) + c.jumlah_untuk_porsi_dasar * portions / porsi[rid]
        urgent_p = 0.35 if friday else 0.15
        week = weeks[weeks <= np.datetime64(day)].max()
        snap = by_week[week]
        pending = day == END
        for i, (id_bahan, q) in enumerate(sorted(need.items()), start=1):
            unit = kat.at[id_bahan, "satuan_baku"]
            qty = _round_qty(q, unit)
            row = dict(request_id=request_id, request_item_id=f"{request_id}-{i:02d}", id_bahan=id_bahan,
                       nama_bahan=kat.at[id_bahan, "nama_bahan"], kategori=kat.at[id_bahan, "kategori"],
                       waktu_permintaan=ts.round("min"), kuantitas_diminta=qty, satuan_baku=unit,
                       urgensi="urgent" if rng.random() < urgent_p else "normal",
                       kuantitas_dibeli=np.nan, harga_aktual_per_satuan=np.nan, total_biaya_aktual=np.nan,
                       harga_penawaran_acuan_per_satuan=np.nan, id_toko_aktual=None, id_toko_dicoba=None,
                       status=STATUS_PENDING, alasan_ketidakpenuhan=None, catatan_harga=None,
                       waktu_pembelian=pd.NaT, minggu_penawaran_acuan=pd.Timestamp(week).date())
            if not pending:
                _shop(row, snap[snap["id_bahan"] == id_bahan], kat.at[id_bahan, "kategori"], ts, rng)
            rows.append(row)

    df = pd.DataFrame(rows)
    df["sumber_data"] = SOURCE
    df["is_simulasi"] = True
    return df


def _shop(row: dict, cand: pd.DataFrame, kategori: str, ts: pd.Timestamp, rng: np.random.Generator) -> None:
    usable = cand[cand["ketersediaan"].isin(["tersedia", "terbatas"]) | cand["ketersediaan"].isna()]
    if usable.empty:
        row.update(status=STATUS_GAGAL, kuantitas_dibeli=0.0, alasan_ketidakpenuhan="tidak_ada_toko_tersedia")
        return
    known = usable[usable["ketersediaan"].notna()]
    pool = known if not known.empty else usable
    if rng.random() < 0.6 and pool["harga_per_satuan_baku"].notna().any():
        offer = pool.loc[pool["harga_per_satuan_baku"].idxmin()]
    else:
        offer = pool.iloc[int(rng.integers(len(pool)))]
    row["id_toko_dicoba"] = offer["id_toko"]
    p_full, p_part = {"tersedia": (0.93, 0.04), "terbatas": (0.40, 0.45)}.get(offer["ketersediaan"], (0.70, 0.10))
    u = rng.random()
    if kategori == "rempah_impor" and rng.random() < 0.02:
        row.update(status=STATUS_GAGAL, kuantitas_dibeli=0.0, alasan_ketidakpenuhan="spesifikasi_tidak_sesuai")
        return
    if u >= p_full + p_part:
        row.update(status=STATUS_GAGAL, kuantitas_dibeli=0.0, alasan_ketidakpenuhan="stok_habis_di_toko")
        return
    if u < p_full:
        bought, status, reason = row["kuantitas_diminta"], STATUS_PENUH, None
    else:
        bought = _round_qty(row["kuantitas_diminta"] * rng.uniform(0.30, 0.85), row["satuan_baku"])
        bought = min(bought, row["kuantitas_diminta"] - (10 if row["satuan_baku"] in ("g", "ml") else 1))
        status, reason = STATUS_SEBAGIAN, "stok_toko_terbatas"
        if bought <= 0:
            bought, status, reason = row["kuantitas_diminta"], STATUS_PENUH, None
    row.update(status=status, kuantitas_dibeli=float(bought), alasan_ketidakpenuhan=reason,
               id_toko_aktual=offer["id_toko"],
               waktu_pembelian=(ts + pd.Timedelta(hours=float(rng.uniform(2, 6)))).round("min"))
    ref = offer["harga_per_satuan_baku"]
    row["harga_penawaran_acuan_per_satuan"] = ref
    if pd.isna(ref):
        row["catatan_harga"] = "harga_penawaran_kosong" if pd.isna(offer["harga_per_satuan"]) else "konversi_satuan_tidak_sah"
        return
    if rng.random() < 0.07:
        row["catatan_harga"] = "harga_belum_dicatat"
        return
    price = round(float(ref * rng.lognormal(0, 0.03)), 2)
    row.update(harga_aktual_per_satuan=price, total_biaya_aktual=round(price * bought, 0), catatan_harga="tercatat")
