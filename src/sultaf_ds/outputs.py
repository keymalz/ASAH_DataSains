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

from . import kpi, simulate

CONTRACT_NAME = "sultaf-analitik-ds"
CONTRACT_VERSION = "0.2.0"
NULL_RULE = ("null = tidak diketahui / belum tercatat, BUKAN 0. Angka 0 berarti benar-benar nol "
             "(mis. kuantitas_dibeli item GAGAL). Frontend wajib menampilkan null sebagai '-' / 'belum tercatat'.")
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


def envelope(name: str, items: pd.DataFrame, data, definisi: dict, generated_at: str, extra_sources=None,
             jenis_data: str = "SIMULASI") -> dict:
    """Amplop standar semua output analitik (kontrak PROPOSED v0.2.0, lihat contracts/KONTRAK_DATA_ANALITIK.md)."""
    t = pd.to_datetime(items["waktu_permintaan"]) if len(items) else pd.Series(dtype="datetime64[ns]")
    periode = ({"mulai": t.min().date().isoformat(), "selesai": t.max().date().isoformat()} if len(t)
               else {"mulai": None, "selesai": None})
    return {
        "kontrak": {"nama": CONTRACT_NAME, "versi": CONTRACT_VERSION, "status": "PROPOSED",
                    "dokumen": "data_science/contracts/KONTRAK_DATA_ANALITIK.md"},
        "nama_output": name,
        "jenis_data": jenis_data,
        "is_simulasi": jenis_data != "CLIENT",
        "label_data": LABEL_SIMULASI if jenis_data != "CLIENT" else "DATA CLIENT SULTAF",
        "periode": {**periode, "zona_waktu": "Asia/Jakarta (WIB)", "basis": "waktu_permintaan"},
        "terakhir_diperbarui": generated_at,
        "generator": "data_science/run_pipeline.py",
        "sumber_data": sorted(set(items["sumber_data"])) + list(extra_sources or []) if len(items) else list(extra_sources or []),
        "aturan_null": NULL_RULE,
        "definisi_metrik": definisi,
        "data": data,
    }


def write_json(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # allow_nan=False: NaN/Infinity bukan JSON sah dan sering dibaca 0 oleh frontend -> gagal keras.
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=_json_default, allow_nan=False), encoding="utf-8")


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
                                     "pct_tidak_terpenuhi_penuh", "pct_terbeli_sebagian", "pct_gagal",
                                     "pengeluaran_per_kelompok"]}, generated_at)
    write_json(out_dir / "ringkasan_pengeluaran.json", spend)
    per_kat.assign(label_data=LABEL_SIMULASI).to_csv(out_dir / "pengeluaran_per_kategori.csv", index=False)
    per_toko.assign(label_data=LABEL_SIMULASI).to_csv(out_dir / "pengeluaran_per_toko.csv", index=False)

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
    recent[cols + ["kekurangan"]].assign(label_data=LABEL_SIMULASI).to_csv(out_dir / "item_belum_terpenuhi_14_hari.csv", index=False)
    ful.assign(label_data=LABEL_SIMULASI).to_csv(out_dir / "pemenuhan_per_bahan.csv", index=False)

    # 3) bahan prioritas
    prio = kpi.bahan_prioritas(items, riwayat, komposisi, katalog)
    pr = envelope("bahan_prioritas", items, _records(prio), {
        "siapkan_supplier_cadangan": "n_toko_tersedia_minggu_terakhir <= 2 (dari riwayat penawaran)",
        "cek_ketersediaan_lebih_awal": "pct_tidak_terpenuhi_penuh (simulasi) >= 20 ATAU pct_obs_habis_atau_terbatas 8 minggu >= 25",
        "pct_obs_habis_atau_terbatas": kpi.DEFINISI["pct_obs_habis_atau_terbatas"],
        "n_toko_tersedia_minggu_terakhir": kpi.DEFINISI["n_toko_tersedia_minggu_terakhir"],
        "skor_prioritas": "2 x cadangan + 1 x cek_awal + min(n_resep_memakai,5)/5; hanya untuk mengurutkan",
        "catatan": "Aturan transparan, BUKAN model prediksi. Ambang bisa diubah setelah ada data Sultaf.",
    }, generated_at, extra_sources=[src_offer])
    write_json(out_dir / "bahan_prioritas.json", pr)
    prio.assign(label_data=LABEL_SIMULASI).to_csv(out_dir / "bahan_prioritas.csv", index=False)
    return {"ringkasan": ring, "n_prioritas": int(len(prio)), "n_belum_terpenuhi_14_hari": int(len(recent))}


FR09_TARGET = "target_kuantitas_diminta"
FR09_FITUR = ["id_bahan", "lag_1", "lag_2", "rata2_4_minggu_sebelumnya", "harga_median_penawaran_minggu_lalu",
              "bulan", "is_ramadan"]
FR09_BUKAN_FITUR = {
    "info_n_item_minggu_target": "dihitung dari minggu target itu sendiri (bocor bila dipakai sebagai fitur)",
    "minggu": "hanya untuk mengurutkan dan split waktu",
    "minggu_lengkap": "penanda kualitas; baris False tidak ikut train/test",
    "split": "penanda pembagian data",
    "satuan_baku": "kunci evaluasi per satuan (bukan fitur numerik)",
    "sumber_data": "provenance",
}


def _weekly_target(items: pd.DataFrame) -> pd.DataFrame:
    it = items.copy()
    it["minggu"] = pd.to_datetime(it["waktu_permintaan"]).dt.to_period("W-SUN").dt.start_time
    return it.groupby(["id_bahan", "satuan_baku", "minggu"]).agg(
        target_kuantitas_diminta=("kuantitas_diminta", "sum"), info_n_item_minggu_target=("request_item_id", "size")).reset_index()


def _harga_mingguan_kausal(riwayat: pd.DataFrame) -> pd.DataFrame:
    """Median harga per satuan baku per bahan per tanggal penawaran, TANPA outlier versi kausal.

    Flag kausal hanya membandingkan dengan minggu-minggu SEBELUMNYA, sehingga
    nilai minggu t tidak bergantung pada data setelah t (Phase 1 memakai flag
    dua sisi yang melihat 3 minggu ke depan: bocor).
    """
    r = riwayat.copy()
    r["minggu"] = pd.to_datetime(r["tanggal_harga"])
    r = r[~r["flag_outlier_kausal"].astype(bool)]
    return r.groupby(["id_bahan", "minggu"])["harga_per_satuan_baku"].median().rename("harga_median_penawaran").reset_index()


def build_fr09_dataset(items: pd.DataFrame, riwayat: pd.DataFrame, out_path: Path, test_frac: float = 0.2,
                       ramadan: tuple = simulate.RAMADAN) -> pd.DataFrame:
    """Dataset mingguan per bahan untuk eksperimen FR-09 (estimasi kuantitas permintaan).

    Target: total kuantitas_diminta per bahan per minggu (Senin-Minggu, satuan baku bahan).
    Semua fitur hanya memakai informasi SEBELUM minggu target (lag/rolling di-shift, harga minggu lalu
    dengan flag outlier kausal). Minggu yang tidak tercakup penuh oleh periode data ditandai
    ``minggu_lengkap = False`` dan tidak masuk train/test. Split waktu: 20% minggu lengkap terakhir = test.
    """
    t = pd.to_datetime(items["waktu_permintaan"])
    mulai, selesai = t.min().normalize(), t.max().normalize()
    weekly = _weekly_target(items)
    weeks = pd.date_range(weekly["minggu"].min(), weekly["minggu"].max(), freq="W-MON")
    grid = pd.MultiIndex.from_product([weekly["id_bahan"].unique(), weeks], names=["id_bahan", "minggu"]).to_frame(index=False)
    grid = grid.merge(weekly[["id_bahan", "satuan_baku"]].drop_duplicates(), on="id_bahan", validate="many_to_one")
    df = grid.merge(weekly, on=["id_bahan", "satuan_baku", "minggu"], how="left")
    # minggu tanpa permintaan di simulasi = benar-benar 0 permintaan (bukan data hilang)
    df[[FR09_TARGET, "info_n_item_minggu_target"]] = df[[FR09_TARGET, "info_n_item_minggu_target"]].fillna(0)
    df = df.sort_values(["id_bahan", "minggu"]).reset_index(drop=True)
    df["minggu_lengkap"] = (df["minggu"] >= mulai) & (df["minggu"] + pd.Timedelta(days=6) <= selesai)
    g = df.groupby("id_bahan")[FR09_TARGET]
    df["lag_1"] = g.shift(1)
    df["lag_2"] = g.shift(2)
    df["rata2_4_minggu_sebelumnya"] = g.transform(lambda s: s.shift(1).rolling(4).mean())
    df = df.merge(_harga_mingguan_kausal(riwayat), on=["id_bahan", "minggu"], how="left")
    df["harga_median_penawaran_minggu_lalu"] = df.groupby("id_bahan")["harga_median_penawaran"].shift(1)
    df = df.drop(columns="harga_median_penawaran")  # harga minggu target tidak dipakai
    df["bulan"] = df["minggu"].dt.month
    week_end = df["minggu"] + pd.Timedelta(days=6)
    df["is_ramadan"] = ((df["minggu"] <= ramadan[1]) & (week_end >= ramadan[0])).astype(int)
    complete = sorted(df.loc[df["minggu_lengkap"], "minggu"].unique())
    cutoff = complete[int(np.floor(len(complete) * (1 - test_frac)))]
    df["split"] = np.where(~df["minggu_lengkap"], "dikecualikan_minggu_tidak_lengkap",
                           np.where(df["minggu"] >= cutoff, "test", "train"))
    df["sumber_data"] = "turunan dari histori_belanja_simulasi (SIMULASI) + riwayat_penawaran (SINTETIS)"
    cols = ["id_bahan", "minggu", "satuan_baku", FR09_TARGET, *[c for c in FR09_FITUR if c != "id_bahan"],
            "info_n_item_minggu_target", "minggu_lengkap", "split", "sumber_data"]
    df = df[cols]
    df.attrs["cutoff_test"] = pd.Timestamp(cutoff).date().isoformat()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    return df


def fr09_spesifikasi(df: pd.DataFrame, generated_at: str) -> dict:
    sp = df["split"].value_counts().to_dict()
    tr, te = df[df["split"] == "train"], df[df["split"] == "test"]
    return {
        "nama_dataset": "fr09_kuantitas_mingguan.csv",
        "label_data": LABEL_SIMULASI, "is_simulasi": True,
        "grain": "satu baris per id_bahan per minggu (Senin)",
        "target": {"kolom": FR09_TARGET, "arti": "total kuantitas_diminta bahan itu pada minggu tsb, satuan = satuan_baku"},
        "fitur_boleh": FR09_FITUR,
        "kolom_bukan_fitur": FR09_BUKAN_FITUR,
        "split": {"aturan": "berdasarkan waktu; 20% minggu LENGKAP terakhir = test",
                  "cutoff_test_mulai": df.attrs.get("cutoff_test"),
                  "train_minggu": [tr["minggu"].min().date().isoformat(), tr["minggu"].max().date().isoformat()],
                  "test_minggu": [te["minggu"].min().date().isoformat(), te["minggu"].max().date().isoformat()],
                  "baris_per_split": {k: int(v) for k, v in sp.items()}},
        "aturan_pakai": [
            "Jangan memakai baris test untuk tuning/pemilihan fitur. Untuk tuning pakai validasi waktu DI DALAM train "
            "(mis. TimeSeriesSplit atau 8 minggu terakhir train sebagai validasi).",
            "Encoder/scaler (mis. one-hot id_bahan, StandardScaler) di-fit pada train saja.",
            "Lag di baris test memakai target asli minggu sebelumnya = skenario prediksi 1 minggu ke depan "
            "dengan asumsi permintaan minggu lalu sudah diketahui.",
            "Laporkan MAE/RMSE per satuan_baku (g, ml, butir, lembar); jangan dirata-rata lintas satuan.",
            "Baris lag_1/lag_2/rata2 kosong (minggu awal) dibuang atau diisi dengan aturan yang di-fit di train.",
            "Metrik ini mengukur kemampuan meniru aturan simulator, BUKAN akurasi di dapur Sultaf.",
        ],
        "audit_kebocoran": "reports/audit_kebocoran_fr09.csv",
        "dibuat_pada": generated_at,
    }


def audit_kebocoran_fr09(df: pd.DataFrame, items: pd.DataFrame, riwayat: pd.DataFrame,
                         n_sample: int = 300, seed: int = 9090) -> tuple[pd.DataFrame, dict]:
    """Hitung ulang fitur tiap baris sampel HANYA dari data sebelum minggu target, lalu bandingkan.

    Bila sebuah fitur memakai data masa depan, nilai hitung-ulang dari data terpotong akan
    berbeda. Juga menghitung ulang dengan metode Phase 1 (flag outlier dua sisi) untuk
    menunjukkan bahwa metode lama memang bocor.
    """
    from . import cleaning as C
    rng = np.random.default_rng(seed)
    ok_rows = df[df["lag_1"].notna()]
    sample = ok_rows.iloc[rng.choice(len(ok_rows), size=min(n_sample, len(ok_rows)), replace=False)]
    it = items.copy()
    it["_t"] = pd.to_datetime(it["waktu_permintaan"])
    rw = riwayat.copy()
    rw["_t"] = pd.to_datetime(rw["tanggal_harga"])
    first_week = df["minggu"].min()
    rows = []
    for r in sample.itertuples():
        t = r.minggu
        past = it[(it["_t"] < t) & (it["id_bahan"] == r.id_bahan)]
        w = _weekly_target(past).set_index("minggu")[FR09_TARGET] if len(past) else pd.Series(dtype=float)
        hist = w.reindex(pd.date_range(first_week, t - pd.Timedelta(days=7), freq="W-MON"), fill_value=0.0)
        lag1 = hist.iloc[-1] if len(hist) >= 1 else np.nan
        lag2 = hist.iloc[-2] if len(hist) >= 2 else np.nan
        r4 = hist.iloc[-4:].mean() if len(hist) >= 4 else np.nan
        rp = rw[(rw["_t"] < t) & (rw["id_bahan"] == r.id_bahan)].sort_values(["id_toko", "_t"]).reset_index(drop=True)
        prev = t - pd.Timedelta(days=7)
        price_new = price_old = np.nan
        if len(rp):
            banding = C.harga_banding(rp)
            causal = C.is_outlier(C.outlier_ratio_kausal(banding, [rp["id_toko"], rp["id_bahan"]]))
            groups = [g.index.to_numpy() for _, g in rp.groupby(["id_toko", "id_bahan"], sort=False)]
            two = C.is_outlier(C.outlier_ratio_dua_sisi(banding, groups)[0])
            at = rp["_t"] == prev
            price_new = rp.loc[at & ~causal, "harga_per_satuan_baku"].median()
            price_old = rp.loc[at & ~two, "harga_per_satuan_baku"].median()
        full_old = riwayat[(pd.to_datetime(riwayat["tanggal_harga"]) == prev) & (riwayat["id_bahan"] == r.id_bahan)
                           & ~riwayat["flag_outlier_harga"].astype(bool)]["harga_per_satuan_baku"].median()

        def same(a, b):
            return (pd.isna(a) and pd.isna(b)) or (pd.notna(a) and pd.notna(b) and abs(float(a) - float(b)) < 1e-6)
        rows.append(dict(id_bahan=r.id_bahan, minggu=t.date(), split=r.split,
                         lag_1_sama=same(r.lag_1, lag1), lag_2_sama=same(r.lag_2, lag2),
                         rata2_4_sama=same(r.rata2_4_minggu_sebelumnya, r4),
                         harga_minggu_lalu_sama=same(r.harga_median_penawaran_minggu_lalu, price_new),
                         metode_phase1_harga_sama=same(full_old, price_old)))
    out = pd.DataFrame(rows)
    checks = ["lag_1_sama", "lag_2_sama", "rata2_4_sama", "harga_minggu_lalu_sama"]
    tr, te = df[df["split"] == "train"], df[df["split"] == "test"]
    summary = {
        "baris_sampel": int(len(out)),
        "fitur_cocok_dengan_hitung_ulang_data_masa_lalu": {c: int(out[c].sum()) for c in checks},
        "semua_fitur_bebas_data_masa_depan": bool(out[checks].all().all()),
        "metode_phase1_flag_dua_sisi_beda_saat_data_dipotong": int((~out["metode_phase1_harga_sama"]).sum()),
        "train_sebelum_test": bool(tr["minggu"].max() < te["minggu"].min()),
        "minggu_tidak_lengkap_di_train_test": int((~df.loc[df["split"].isin(["train", "test"]), "minggu_lengkap"]).sum()),
        "pct_minggu_test": round(100 * te["minggu"].nunique() / df.loc[df["minggu_lengkap"], "minggu"].nunique(), 1),
    }
    return out, summary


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


def build_penawaran_output(terkini: pd.DataFrame, out_dir: Path, generated_at: str) -> dict:
    """Penawaran terkini per toko-bahan untuk tampilan supplier / input Gen AI (harga PENAWARAN, bukan pengeluaran)."""
    t = pd.to_datetime(terkini["tanggal_observasi_terakhir"])
    obj = {
        "kontrak": {"nama": CONTRACT_NAME, "versi": CONTRACT_VERSION, "status": "PROPOSED",
                    "dokumen": "data_science/contracts/KONTRAK_DATA_ANALITIK.md"},
        "nama_output": "penawaran_terkini",
        "jenis_data": "SINTETIS",
        "is_simulasi": True,
        "label_data": "DATA DEMO: nama & alamat toko publik, harga/stok SINTETIS - bukan harga pasar terverifikasi",
        "periode": {"mulai": t.min().date().isoformat(), "selesai": t.max().date().isoformat(),
                    "zona_waktu": "Asia/Jakarta (WIB)", "basis": "tanggal_observasi_terakhir"},
        "terakhir_diperbarui": generated_at,
        "generator": "data_science/run_pipeline.py",
        "sumber_data": sorted(set(terkini["sumber_data"])),
        "aturan_null": NULL_RULE,
        "definisi_metrik": {
            "ketersediaan_observasi_terakhir": "Status stok yang dilaporkan di observasi terakhir; satu-satunya status yang boleh ditampilkan sebagai 'status terakhir'.",
            "status_harga": "TERBARU_VALID = harga dari observasi terakhir. FALLBACK_HISTORIS_* = harga dari observasi lebih lama "
                            "(tampilkan tanggal_harga dan label 'harga lama'). TIDAK_ADA_HARGA_VALID = jangan tampilkan angka.",
            "harga_per_satuan_baku": "Harga penawaran per satuan baku; bukan harga beli aktual.",
        },
        "data": _records(terkini[["id_toko", "nama_toko", "id_bahan", "nama_bahan", "tanggal_observasi_terakhir",
                                  "ketersediaan_observasi_terakhir", "status_harga", "is_fallback_historis", "tanggal_harga",
                                  "umur_harga_hari", "harga_per_satuan", "satuan_harga", "harga_per_satuan_baku", "satuan_baku",
                                  "ketersediaan_saat_harga", "catatan_harga"]]),
    }
    write_json(out_dir / "penawaran_terkini.json", obj)
    return {"pasangan": int(len(terkini)), "status_harga": terkini["status_harga"].value_counts().to_dict()}
