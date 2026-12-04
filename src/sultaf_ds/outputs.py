"""Output siap integrasi (JSON + CSV) dan dataset untuk eksperimen FR-09.

Format JSON di sini adalah USULAN karena kontrak data DS <-> Full-stack belum
disepakati. Setiap file membawa periode, sumber data, label simulasi, waktu
pembuatan, dan definisi metrik.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import kpi

SCHEMA_VERSION = "0.1.0-usulan"
LABEL_SIMULASI = "DATA SIMULASI/DEMO - bukan data operasional atau keuangan Sultaf Restaurant"


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, (pd.Timestamp, dt.date, dt.datetime)):
        return o.isoformat()
    if o is pd.NaT:
        return None
    raise TypeError(type(o))


def _records(df: pd.DataFrame) -> list[dict]:
    clean = df.astype(object).where(pd.notna(df), None)
    return clean.to_dict("records")


def envelope(name: str, items: pd.DataFrame, data, definisi: dict, generated_at: str, extra_sources=None) -> dict:
    t = pd.to_datetime(items["waktu_permintaan"])
    return {
        "schema_version": SCHEMA_VERSION,
        "nama_output": name,
        "status_kontrak": "USULAN DS - belum disepakati dengan Full-stack (Akyaz/Zaidaan/Gurat)",
        "label_data": LABEL_SIMULASI,
        "is_simulasi": True,
        "periode": {"mulai": t.min().date().isoformat(), "selesai": t.max().date().isoformat()},
        "sumber_data": sorted(set(items["sumber_data"])) + list(extra_sources or []),
        "dibuat_pada": generated_at,
        "generator": "data_science/run_pipeline.py",
        "definisi_metrik": definisi,
        "data": data,
    }


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=_json_default), encoding="utf-8")


def build_integration_outputs(items, riwayat, komposisi, katalog, toko, out_dir: Path, generated_at: str) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    src_offer = "riwayat_penawaran (SINTETIS, harga penawaran bukan pengeluaran)"

    # 1) ringkasan pengeluaran
    ring = kpi.ringkasan_pengeluaran(items)
    per_kat = kpi.pengeluaran_per(items, "kategori")
    per_toko = kpi.pengeluaran_per(items.merge(toko[["id_toko", "nama_toko"]], left_on="id_toko_aktual",
                                               right_on="id_toko", how="left"), "nama_toko")
    items_m = items.copy()
    items_m["bulan"] = pd.to_datetime(items_m["waktu_permintaan"]).dt.strftime("%Y-%m")
    per_bulan = kpi.pengeluaran_per(items_m, "bulan").sort_values("bulan")
    spend = envelope("ringkasan_pengeluaran", items, {
        "ringkasan": ring,
        "per_kategori": _records(per_kat),
        "per_toko": _records(per_toko),
        "per_bulan": _records(per_bulan),
        "catatan_tampilan": "Tampilkan cakupan_harga_pct di samping total Rp. Jika < 100%, tulis 'tercatat dari X% item'.",
    }, {k: kpi.DEFINISI[k] for k in ["total_pengeluaran_tercatat_idr", "item_terbeli", "item_terbeli_dengan_harga",
                                     "cakupan_harga_pct", "item_selesai", "pct_terpenuhi_penuh",
                                     "pct_tidak_terpenuhi_penuh", "pct_gagal"]}, generated_at)
    write_json(out_dir / "ringkasan_pengeluaran.json", spend)
    per_kat.to_csv(out_dir / "pengeluaran_per_kategori.csv", index=False)
    per_toko.to_csv(out_dir / "pengeluaran_per_toko.csv", index=False)

    # 2) item belum terpenuhi (daftar item terakhir + ringkasan per bahan)
    open_items = items[items["status"].isin(["TERBELI_SEBAGIAN", "GAGAL", "PENDING"])].copy()
    open_items = open_items.sort_values("waktu_permintaan", ascending=False)
    cols = ["request_id", "request_item_id", "id_bahan", "nama_bahan", "waktu_permintaan", "urgensi", "kuantitas_diminta",
            "kuantitas_dibeli", "satuan_baku", "status", "alasan_ketidakpenuhan", "id_toko_dicoba"]
    open_items["kekurangan"] = open_items["kuantitas_diminta"] - open_items["kuantitas_dibeli"]
    recent = open_items[pd.to_datetime(open_items["waktu_permintaan"]) >= pd.to_datetime(items["waktu_permintaan"]).max() - pd.Timedelta(days=14)]
    ful = kpi.pemenuhan_per_bahan(items)
    unmet = envelope("item_belum_terpenuhi", items, {
        "item_14_hari_terakhir": _records(recent[cols + ["kekurangan"]]),
        "per_bahan": _records(ful),
    }, {k: kpi.DEFINISI[k] for k in ["item_selesai", "pct_tidak_terpenuhi_penuh", "pct_gagal", "pct_kuantitas_terpenuhi"]}
       | {"kekurangan": "kuantitas_diminta - kuantitas_dibeli (kosong untuk PENDING)"}, generated_at)
    write_json(out_dir / "item_belum_terpenuhi.json", unmet)
    recent[cols + ["kekurangan"]].to_csv(out_dir / "item_belum_terpenuhi_14_hari.csv", index=False)
    ful.to_csv(out_dir / "pemenuhan_per_bahan.csv", index=False)

    # 3) bahan prioritas
    prio = kpi.bahan_prioritas(items, riwayat, komposisi, katalog)
    pr = envelope("bahan_prioritas", items, _records(prio), {
        "siapkan_supplier_cadangan": "n_toko_tersedia_minggu_terakhir <= 2 (dari riwayat penawaran)",
        "cek_ketersediaan_lebih_awal": "pct_tidak_terpenuhi_penuh (simulasi) >= 20 ATAU pct_obs_habis_atau_terbatas 8 minggu >= 25",
        "skor_prioritas": "2 x cadangan + 1 x cek_awal + min(n_resep_memakai,5)/5; hanya untuk mengurutkan",
        "catatan": "Aturan transparan, BUKAN model prediksi. Ambang bisa diubah setelah ada data Sultaf.",
    }, generated_at, extra_sources=[src_offer])
    write_json(out_dir / "bahan_prioritas.json", pr)
    prio.to_csv(out_dir / "bahan_prioritas.csv", index=False)
    return {"ringkasan": ring, "n_prioritas": int(len(prio)), "n_belum_terpenuhi_14_hari": int(len(recent))}


def build_fr09_dataset(items: pd.DataFrame, riwayat: pd.DataFrame, out_path: Path, test_frac: float = 0.2) -> pd.DataFrame:
    """Dataset mingguan per bahan untuk eksperimen FR-09 (estimasi kuantitas permintaan).

    Target: total kuantitas_diminta per bahan per minggu (satuan baku bahan).
    Semua fitur hanya memakai informasi SEBELUM minggu target (lag/rolling di-shift).
    Split waktu: 20% minggu terakhir = test. Jangan dipakai untuk tuning.
    """
    it = items.copy()
    it["minggu"] = pd.to_datetime(it["waktu_permintaan"]).dt.to_period("W-SUN").dt.start_time
    weekly = it.groupby(["id_bahan", "satuan_baku", "minggu"]).agg(
        target_kuantitas_diminta=("kuantitas_diminta", "sum"), n_item_permintaan=("request_item_id", "size")).reset_index()
    weeks = pd.date_range(weekly["minggu"].min(), weekly["minggu"].max(), freq="W-MON")
    grid = pd.MultiIndex.from_product([weekly["id_bahan"].unique(), weeks], names=["id_bahan", "minggu"]).to_frame(index=False)
    grid = grid.merge(weekly[["id_bahan", "satuan_baku"]].drop_duplicates(), on="id_bahan")
    df = grid.merge(weekly, on=["id_bahan", "satuan_baku", "minggu"], how="left")
    df[["target_kuantitas_diminta", "n_item_permintaan"]] = df[["target_kuantitas_diminta", "n_item_permintaan"]].fillna(0)
    df = df.sort_values(["id_bahan", "minggu"]).reset_index(drop=True)
    g = df.groupby("id_bahan")["target_kuantitas_diminta"]
    df["lag_1"] = g.shift(1)
    df["lag_2"] = g.shift(2)
    df["rata2_4_minggu_sebelumnya"] = g.transform(lambda s: s.shift(1).rolling(4).mean())
    r = riwayat.copy()
    r["minggu"] = pd.to_datetime(r["tanggal_harga"])
    r = r[~r["flag_outlier_harga"].astype(bool)]
    price = r.groupby(["id_bahan", "minggu"])["harga_per_satuan_baku"].median().rename("harga_median_penawaran").reset_index()
    df = df.merge(price, on=["id_bahan", "minggu"], how="left")
    df["harga_median_penawaran_minggu_lalu"] = df.groupby("id_bahan")["harga_median_penawaran"].shift(1)
    df = df.drop(columns="harga_median_penawaran")  # harga minggu target tidak dipakai (bisa bocor)
    df["bulan"] = df["minggu"].dt.month
    df["is_ramadan"] = df["minggu"].between("2026-02-16", "2026-03-19").astype(int)
    cutoff = weeks[int(np.floor(len(weeks) * (1 - test_frac)))]
    df["split"] = np.where(df["minggu"] >= cutoff, "test", "train")
    df["sumber_data"] = "turunan dari histori_belanja_simulasi (SIMULASI) + riwayat_penawaran (SINTETIS)"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    return df


def baseline_fr09(df: pd.DataFrame) -> pd.DataFrame:
    """Baseline sederhana pada test set (referensi untuk Fariz, bukan model final).

    MAE/RMSE dihitung PER satuan baku karena gram, ml, dan butir tidak boleh dijumlahkan.
    """
    test = df[(df["split"] == "test")].copy()
    rows = []
    for unit, g in test.groupby("satuan_baku"):
        for name, col in [("naif_minggu_lalu", "lag_1"), ("rata2_4_minggu", "rata2_4_minggu_sebelumnya")]:
            ok = g[col].notna()
            err = g.loc[ok, "target_kuantitas_diminta"] - g.loc[ok, col]
            rows.append(dict(satuan_baku=unit, baseline=name, n_baris_test=int(ok.sum()),
                             MAE=round(float(err.abs().mean()), 1), RMSE=round(float(np.sqrt((err ** 2).mean())), 1),
                             rata2_target=round(float(g.loc[ok, "target_kuantitas_diminta"].mean()), 1)))
    return pd.DataFrame(rows)
