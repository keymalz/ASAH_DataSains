"""Bandingkan hasil cleaning dari file mentah dengan workbook referensi v1.

v1 HANYA dipakai sebagai pembanding. Pipeline tidak membaca nilai v1 untuk
menghasilkan output, kecuali atribut yang memang tidak ada di file mentah
(kategori bahan dan atribut toko) lewat file config/enrichment_*.csv.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import parsers as P


def _excel_date(series: pd.Series) -> pd.Series:
    return series.map(lambda v: P.parse_date(v).value)


def compare(tables: dict[str, pd.DataFrame], v1_path: Path) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    v1 = pd.read_excel(v1_path, sheet_name=None, dtype=object)
    rows, details = [], {}

    def add(table, check, n_compared, n_match, note=""):
        rows.append(dict(tabel=table, pemeriksaan=check, dibandingkan=int(n_compared), sama=int(n_match),
                         beda=int(n_compared - n_match),
                         persen_sama=round(100 * n_match / n_compared, 2) if n_compared else None, catatan=note))

    # katalog
    a, b = tables["katalog_bahan"], v1["katalog_bahan"]
    add("katalog_bahan", "jumlah baris", 1, int(len(a) == len(b)), f"bersih={len(a)}, v1={len(b)}")
    m = a.merge(b, on="id_bahan", suffixes=("", "_v1"))
    for col in ["nama_bahan", "alias_nama", "spesifikasi", "satuan_baku"]:
        same = (m[col].astype(str) == m[f"{col}_v1"].astype(str))
        add("katalog_bahan", col, len(m), same.sum())
        if (~same).any():
            details[f"katalog_{col}"] = m.loc[~same, ["id_bahan", col, f"{col}_v1"]]

    # resep
    a, b = tables["resep_standar"], v1["resep_standar"]
    m = a.merge(b, on="recipe_id", suffixes=("", "_v1"))
    add("resep_standar", "jumlah baris", 1, int(len(a) == len(b)), f"bersih={len(a)}, v1={len(b)}")
    for col in ["nama_menu", "porsi_dasar"]:
        same = m[col].astype(str) == m[f"{col}_v1"].astype(str)
        add("resep_standar", col, len(m), same.sum())
        if (~same).any():
            details[f"resep_{col}"] = m.loc[~same, ["recipe_id", col, f"{col}_v1"]]

    # komposisi
    a, b = tables["komposisi_resep"], v1["komposisi_resep"].copy()
    b["jumlah_untuk_porsi_dasar"] = pd.to_numeric(b["jumlah_untuk_porsi_dasar"])
    m = a.merge(b, on=["recipe_id", "id_bahan"], how="outer", suffixes=("", "_v1"), indicator=True)
    add("komposisi_resep", "kunci (recipe_id,id_bahan) sama", len(m), (m["_merge"] == "both").sum())
    both = m[m["_merge"] == "both"]
    same = np.isclose(both["jumlah_untuk_porsi_dasar"].astype(float), both["jumlah_untuk_porsi_dasar_v1"].astype(float), equal_nan=False)
    add("komposisi_resep", "jumlah (satuan baku)", len(both), same.sum(), "beda = baris yang sengaja dibiarkan kosong/di-review")
    details["komposisi_jumlah"] = both.loc[~same, ["recipe_id", "id_bahan", "jumlah_untuk_porsi_dasar", "satuan",
                                                   "jumlah_untuk_porsi_dasar_v1", "satuan_v1", "flag_cleaning"]]

    # toko
    a, b = tables["toko"], v1["toko"]
    m = a.merge(b, on="id_toko", suffixes=("", "_v1"))
    same = m["nama_toko"] == m["nama_toko_v1"]
    add("toko", "nama_toko", len(m), same.sum())
    if (~same).any():
        details["toko_nama"] = m.loc[~same, ["id_toko", "nama_toko", "nama_toko_v1"]]

    # riwayat penawaran
    a = tables["riwayat_penawaran"].copy()
    b = v1["riwayat_harga_mingguan"].copy()
    b["tanggal_harga"] = _excel_date(b["tanggal_harga"])
    for c in ["harga_per_satuan", "faktor_ke_satuan_baku"]:
        b[c] = pd.to_numeric(b[c])
    m = a.merge(b, on=["id_toko", "id_bahan", "tanggal_harga"], how="outer", suffixes=("", "_v1"), indicator=True)
    add("riwayat_penawaran", "jumlah baris", 1, int(len(a) == len(b)), f"bersih={len(a)}, v1={len(b)}")
    add("riwayat_penawaran", "kunci (toko,bahan,tanggal) sama", len(m), (m["_merge"] == "both").sum())
    both = m[m["_merge"] == "both"].copy()
    hp = both["harga_per_satuan"].astype(float)
    hv = both["harga_per_satuan_v1"].astype(float)
    same = (hp.isna() & hv.isna()) | np.isclose(hp, hv)
    add("riwayat_penawaran", "harga_per_satuan (NaN=NaN dihitung sama)", len(both), same.sum())
    details["riwayat_harga"] = both.loc[~same, ["id_toko", "id_bahan", "tanggal_harga", "harga_sumber", "harga_per_satuan",
                                                "harga_per_satuan_v1", "label_anomali"]]
    ka, kv = both["ketersediaan"], both["ketersediaan_v1"]
    av = (ka.isna() & kv.isna()) | (ka.astype(str) == kv.astype(str))
    add("riwayat_penawaran", "ketersediaan (NaN=NaN dihitung sama)", len(both), av.sum())
    details["riwayat_ketersediaan"] = both.loc[~av, ["id_toko", "id_bahan", "tanggal_harga", "ketersediaan", "ketersediaan_v1", "label_anomali"]]
    hb_a = both["harga_per_satuan_baku"].astype(float)
    hb_v = hv / both["faktor_ke_satuan_baku_v1"]
    same_b = (hb_a.isna() & hb_v.isna()) | np.isclose(hb_a, hb_v)
    add("riwayat_penawaran", "harga_per_satuan_baku", len(both), same_b.sum(),
        "beda yang diharapkan: telur (kg->butir) & roti pita (pak->lembar) sengaja kosong")
    details["riwayat_harga_baku"] = (both.loc[~same_b].groupby(["id_bahan", "satuan_harga", "satuan_baku"]).size()
                                     .rename("n").reset_index())

    # deteksi outlier vs label v1 (IN-SAMPLE: aturan disesuaikan sambil melihat label ini; lihat validation.py)
    truth = both["label_anomali"].isin(["outlier_tinggi", "outlier_salah_input_nol"])
    pred = both["flag_outlier_harga"].astype(bool)
    tp, fp, fn = int((truth & pred).sum()), int((~truth & pred).sum()), int((truth & ~pred).sum())
    add("riwayat_penawaran", "deteksi outlier vs label v1 (in-sample, optimistis)", tp + fn, tp,
        f"TP={tp}, FP={fp}, FN={fn}, precision={tp / (tp + fp):.3f}" if tp + fp else "")
    details["outlier_fn_fp"] = both.loc[truth ^ pred, ["id_toko", "id_bahan", "tanggal_harga", "harga_per_satuan",
                                                       "rasio_ke_median_lokal", "flag_outlier_harga", "label_anomali"]]

    # penawaran terkini
    a, b = tables["penawaran_terkini"], v1["penawaran_terkini"]
    sa = set(zip(a.id_toko, a.id_bahan)); sb = set(zip(b.id_toko, b.id_bahan))
    add("penawaran_terkini", "pasangan (toko,bahan) sama", len(sa | sb), len(sa & sb),
        f"bersih={len(a)}, v1={len(b)}; hanya di bersih={sorted(sa - sb)}, hanya di v1={sorted(sb - sa)}. "
        "Beda aturan (disetujui supervisor): v1 membuang pasangan yang baris terakhirnya outlier; pipeline ini "
        "tetap menampilkan observasi terakhir dan memakai harga valid sebelumnya dengan status_harga=FALLBACK_HISTORIS_* "
        "(bukan harga terkini terverifikasi)")

    # intent
    a, b = tables["intent_berlabel"], v1["intent_berlabel"]
    m = a.merge(b, on="text", how="outer", suffixes=("", "_v1"), indicator=True)
    add("intent_berlabel", "teks sama", len(m), (m["_merge"] == "both").sum(), f"bersih={len(a)}, v1={len(b)}")
    both = m[m["_merge"] == "both"]
    add("intent_berlabel", "label", len(both), (both["label"] == both["label_v1"]).sum())
    details["intent_beda"] = m.loc[m["_merge"] != "both", ["text", "label", "label_v1", "_merge"]]

    return pd.DataFrame(rows), details
