"""Rekonsiliasi SELURUH 304 baris Kasus Uji Draft Belanja terhadap data bersih.

Kasus uji adalah kunci evaluasi Gen AI: isinya TIDAK diubah. Modul ini hanya
memeriksa apakah kunci itu konsisten dengan data bersih, dan mengelompokkan
setiap baris ke salah satu jalur pemeriksaan:

* A_OK_RESEP          expected_status OK + expected_recipe_id terisi.
                      Rumus: komposisi_bersih x porsi_pesan / porsi_dasar.
* B_OK_BAHAN_LANGSUNG expected_status OK tanpa resep (koki menyebut bahan + jumlah).
                      Jumlah di pesan dikonversi ke satuan baku HANYA bila konversi sah.
* C_STATUS_NON_OK     AMBIGU_*, JUMLAH_TIDAK_JELAS, *_TIDAK_ADA, TIDAK_ADA_SUPPLIER.
                      Dicek apakah alasan status itu memang benar di data bersih.

Grain sheet: satu baris per (case_id, kandidat resep/bahan). 45 case_id, 304 baris.
Tidak ada baris yang dibuang: baris yang gagal tetap tampil dengan alasannya.
"""

from __future__ import annotations

import re

import pandas as pd

from . import parsers as P

_QTY = re.compile(r"(\d+(?:[.,]\d+)?|setengah)\s*(kilogram|kilo|kg|ons|gram|gr|g|liter|ltr|l|ml|butir)\b", re.I)
_PORSI = re.compile(r"(\d+)\s*(porsi|pax|orang|org)")


def _hasil(kelompok, hasil, alasan, **extra):
    return dict(kelompok_evaluasi=kelompok, hasil=hasil, alasan=alasan, **extra)


def _cek_resep(r, comp, porsi):
    m = _PORSI.search(str(r.pesan_koki).lower())
    n = int(m.group(1)) if m else None
    base = comp.get((r.expected_recipe_id, r.expected_id_bahan))
    if n is None:
        return _hasil("A_OK_RESEP", "TIDAK_BISA_DIVERIFIKASI", "jumlah porsi tidak terbaca di pesan", n_porsi=None, nilai_dari_data_bersih=None)
    if base is None or pd.isna(base):
        return _hasil("A_OK_RESEP", "TIDAK_COCOK",
                      "komposisi bersih kosong/tidak ada untuk pasangan resep-bahan ini (lihat review_queue)",
                      n_porsi=n, nilai_dari_data_bersih=None)
    val = base * n / porsi[r.expected_recipe_id]
    ok = abs(val - float(r.expected_jumlah)) < 1e-6
    return _hasil("A_OK_RESEP", "COCOK" if ok else "TIDAK_COCOK",
                  "komposisi_bersih x porsi / porsi_dasar" + ("" if ok else f" = {val:g}, kunci = {r.expected_jumlah:g}"),
                  n_porsi=n, nilai_dari_data_bersih=val)


def _cek_bahan_langsung(r, urutan, satuan_baku):
    qty = _QTY.findall(str(r.pesan_koki))
    if urutan >= len(qty):
        return _hasil("B_OK_BAHAN_LANGSUNG", "TIDAK_BISA_DIVERIFIKASI", "jumlah+satuan tidak terbaca di pesan",
                      nilai_dari_data_bersih=None)
    num, unit = qty[urutan]
    num = 0.5 if num.lower() == "setengah" else float(num.replace(",", "."))
    target = satuan_baku.get(r.expected_id_bahan)
    if target != r.expected_satuan:
        return _hasil("B_OK_BAHAN_LANGSUNG", "TIDAK_COCOK", f"expected_satuan {r.expected_satuan} != satuan baku katalog {target}",
                      nilai_dari_data_bersih=None)
    f = P.conversion_factor(unit.lower(), target)
    if f is None:
        return _hasil("B_OK_BAHAN_LANGSUNG", "TIDAK_BISA_DIVERIFIKASI",
                      f"kunci butuh konversi {unit} -> {target} yang tidak sah tanpa faktor kemasan "
                      f"(kunci menyiratkan {float(r.expected_jumlah) / num:g} {target}/{unit}); konversi ini DITOLAK supervisor",
                      nilai_dari_data_bersih=None)
    val = num * f
    ok = abs(val - float(r.expected_jumlah)) < 1e-6
    return _hasil("B_OK_BAHAN_LANGSUNG", "COCOK" if ok else "TIDAK_COCOK",
                  f"{num:g} {unit} -> {val:g} {target}", nilai_dari_data_bersih=val)


def _nama_cocok(pesan: str, names: list[str]) -> list[str]:
    p = f" {P.match_key(pesan) or ''} "
    return [n for n in names if n and len(n) >= 4 and f" {n} " in p]


def _cek_non_ok(g: pd.DataFrame, katalog, resep, riwayat) -> list[dict]:
    status = g["expected_status"].iloc[0]
    pesan = str(g["pesan_koki"].iloc[0])
    out = []
    kat_ids, rsp_ids = set(katalog.id_bahan), set(resep.recipe_id)
    if status in ("AMBIGU_MENU", "AMBIGU_BAHAN"):
        col, ref = ("expected_recipe_id", rsp_ids) if status == "AMBIGU_MENU" else ("expected_id_bahan", kat_ids)
        ids = g[col].dropna()
        ok = len(ids) >= 2 and ids.isin(ref).all()
        res = _hasil("C_STATUS_NON_OK", "KONSISTEN" if ok else "TIDAK_KONSISTEN",
                     f"{len(ids)} kandidat {col}, semuanya ada di data bersih" if ok else f"kandidat {col} < 2 atau tidak dikenal")
    elif status == "JUMLAH_TIDAK_JELAS":
        ok = not re.search(r"\d", pesan)
        res = _hasil("C_STATUS_NON_OK", "KONSISTEN" if ok else "TIDAK_KONSISTEN",
                     "pesan tidak memuat angka jumlah" if ok else "pesan memuat angka; cek ulang status")
    elif status == "MENU_TIDAK_ADA":
        hits = _nama_cocok(pesan, [P.match_key(n) for n in resep.nama_menu])
        ok = not hits and g["expected_recipe_id"].isna().all()
        res = _hasil("C_STATUS_NON_OK", "KONSISTEN" if ok else "TIDAK_KONSISTEN",
                     "tidak ada nama menu resep di pesan" if ok else f"nama menu ditemukan: {hits}")
    elif status == "BAHAN_TIDAK_ADA":
        names = [P.match_key(n) for n in katalog.nama_bahan] + [
            P.match_key(a) for al in katalog.alias_nama.dropna() for a in str(al).split("|")]
        hits = _nama_cocok(pesan, names)
        ok = not hits and g["expected_id_bahan"].isna().all()
        res = _hasil("C_STATUS_NON_OK", "KONSISTEN" if ok else "TIDAK_KONSISTEN",
                     "tidak ada nama/alias bahan katalog di pesan" if ok else f"nama/alias ditemukan: {hits}")
    elif status == "TIDAK_ADA_SUPPLIER":
        ids = g["expected_id_bahan"].dropna()
        n_offer = int(riwayat["id_bahan"].isin(ids).sum())
        ok = len(ids) > 0 and ids.isin(kat_ids).all() and n_offer == 0
        res = _hasil("C_STATUS_NON_OK", "KONSISTEN" if ok else "TIDAK_KONSISTEN",
                     f"bahan ada di katalog, {n_offer} baris penawaran di riwayat")
    else:
        res = _hasil("C_STATUS_NON_OK", "TIDAK_BISA_DIVERIFIKASI", f"status {status} belum punya aturan cek")
    for _ in range(len(g)):
        out.append(dict(res, n_porsi=None, nilai_dari_data_bersih=None))
    return out


def rekonsiliasi(kasus: pd.DataFrame, katalog: pd.DataFrame, resep: pd.DataFrame,
                 komposisi: pd.DataFrame, riwayat: pd.DataFrame) -> pd.DataFrame:
    comp = komposisi.set_index(["recipe_id", "id_bahan"])["jumlah_untuk_porsi_dasar"]
    porsi = resep.set_index("recipe_id")["porsi_dasar"]
    satuan_baku = katalog.set_index("id_bahan")["satuan_baku"]
    rows: list[dict] = []
    k = kasus.sort_values("sumber_baris_excel").reset_index(drop=True)
    for case_id, g in k.groupby("case_id", sort=False):
        status = g["expected_status"].iloc[0]
        if status == "OK":
            urutan = 0
            for r in g.itertuples():
                if pd.notna(r.expected_recipe_id):
                    rows.append(dict(_cek_resep(r, comp, porsi), idx=r.Index))
                else:
                    rows.append(dict(_cek_bahan_langsung(r, urutan, satuan_baku), idx=r.Index))
                    urutan += 1
        else:
            for r, res in zip(g.itertuples(), _cek_non_ok(g, katalog, resep, riwayat)):
                rows.append(dict(res, idx=r.Index))
    res = pd.DataFrame(rows).set_index("idx")
    out = k.join(res)
    cols = ["sumber_baris_excel", "case_id", "pesan_koki", "expected_status", "expected_recipe_id", "expected_id_bahan",
            "expected_jumlah", "expected_satuan", "kelompok_evaluasi", "n_porsi", "nilai_dari_data_bersih", "hasil", "alasan"]
    return out[cols]


def ringkasan(rek: pd.DataFrame) -> pd.DataFrame:
    g = rek.groupby(["kelompok_evaluasi", "hasil"]).agg(baris=("case_id", "size"), case_id_unik=("case_id", "nunique"))
    return g.reset_index()
