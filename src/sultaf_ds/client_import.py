"""Impor batch data asli dari Sultaf ke skema yang sama, tanpa mencampur data sintetis.

Alur:
1. File client disimpan apa adanya di ``data/client_batches/`` (tidak diedit).
2. Nama/ID sumber dipetakan ke ID internal stabil (``B001``, ``T01``) lewat
   ``config/id_mapping.csv``; bila belum ada, dicoba nama/alias katalog.
3. Baris yang tidak bisa dipetakan atau nilainya tidak sah masuk review,
   tidak ditebak.
4. Ledger menyimpan SEMUA versi. Kunci = (id_toko, id_bahan, tanggal_harga).
   Batch baru untuk kunci yang sama menonaktifkan versi lama (tidak dihapus).
5. Impor ulang file yang sama (hash identik) tidak menambah baris.

Data client punya ``sumber_data`` sendiri dan TIDAK pernah digabung dengan
histori simulasi atau penawaran sintetis.
"""

from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path

import pandas as pd

from . import parsers as P

LEDGER_COLS = ["batch_id", "file_sha256", "diimpor_pada", "baris_sumber", "id_toko", "id_bahan", "tanggal_harga",
               "harga_per_satuan", "satuan_harga", "faktor_ke_satuan_baku", "satuan_baku", "harga_per_satuan_baku",
               "ketersediaan", "nama_bahan_sumber", "nama_toko_sumber", "sumber_data", "is_dummy", "aktif",
               "digantikan_oleh_batch"]
REQUIRED = ["nama_bahan_sumber", "nama_toko_sumber", "tanggal", "harga", "satuan_harga", "ketersediaan"]


def _lookup(katalog: pd.DataFrame, toko: pd.DataFrame, mapping: pd.DataFrame):
    bahan, store = {}, {}
    for r in katalog.itertuples():
        for name in [r.nama_bahan, *(str(r.alias_nama).split("|") if pd.notna(r.alias_nama) else [])]:
            bahan.setdefault(P.match_key(name), r.id_bahan)
        bahan[P.match_key(r.id_bahan)] = r.id_bahan
    for r in toko.itertuples():
        store[P.match_key(r.nama_toko)] = r.id_toko
        store[P.match_key(r.id_toko)] = r.id_toko
    for r in mapping.itertuples():  # mapping eksplisit menang atas tebakan nama
        target = bahan if r.entitas == "bahan" else store
        target[P.match_key(r.kunci_sumber)] = r.id_internal
    return bahan, store


def import_batch(batch_path: Path, ledger_path: Path, review_path: Path, katalog: pd.DataFrame,
                 toko: pd.DataFrame, mapping: pd.DataFrame, sumber_data: str, is_dummy: bool,
                 now: str | None = None) -> dict:
    batch_path, ledger_path = Path(batch_path), Path(ledger_path)
    sha = hashlib.sha256(batch_path.read_bytes()).hexdigest()
    batch_id = f"{batch_path.stem}@{sha[:10]}"
    ledger = pd.read_csv(ledger_path, dtype=str) if ledger_path.exists() else pd.DataFrame(columns=LEDGER_COLS)
    if (ledger["file_sha256"] == sha).any():
        return {"batch_id": batch_id, "status": "SUDAH_DIIMPOR", "baris_baru": 0, "baris_review": 0,
                "versi_digantikan": 0, "total_baris_ledger": int(len(ledger))}

    raw = pd.read_csv(batch_path, dtype=str)
    missing = [c for c in REQUIRED if c not in raw.columns]
    if missing:
        raise ValueError(f"Kolom wajib tidak ada di {batch_path.name}: {missing}")
    bahan_map, toko_map = _lookup(katalog, toko, mapping)
    base = katalog.set_index("id_bahan")["satuan_baku"]
    now = now or dt.datetime.now().isoformat(timespec="seconds")
    good, review = [], []
    for i, r in raw.iterrows():
        id_bahan = bahan_map.get(P.match_key(r["nama_bahan_sumber"]))
        id_toko = toko_map.get(P.match_key(r["nama_toko_sumber"]))
        tanggal = P.parse_date(r["tanggal"]).value
        harga = P.parse_price(r["harga"])
        unit = P.canonical_unit(r["satuan_harga"])
        issues = []
        if id_bahan is None:
            issues.append("bahan_tidak_terpetakan")
        if id_toko is None:
            issues.append("toko_tidak_terpetakan")
        if tanggal is None:
            issues.append("tanggal_tidak_terbaca")
        if issues:
            review.append(dict(batch_id=batch_id, baris_sumber=i + 2, isu="|".join(issues), **r.to_dict()))
            continue
        factor = P.conversion_factor(unit, base[id_bahan]) if unit else None
        good.append(dict(batch_id=batch_id, file_sha256=sha, diimpor_pada=now, baris_sumber=i + 2, id_toko=id_toko,
                         id_bahan=id_bahan, tanggal_harga=tanggal.isoformat(), harga_per_satuan=harga,
                         satuan_harga=unit, faktor_ke_satuan_baku=factor, satuan_baku=base[id_bahan],
                         harga_per_satuan_baku=(harga / factor) if (harga and factor) else None,
                         ketersediaan=P.parse_availability(r["ketersediaan"]),
                         nama_bahan_sumber=r["nama_bahan_sumber"], nama_toko_sumber=r["nama_toko_sumber"],
                         sumber_data=sumber_data, is_dummy=is_dummy, aktif=True, digantikan_oleh_batch=None))
    new = pd.DataFrame(good, columns=LEDGER_COLS).astype(str).replace({"None": None, "nan": None})
    superseded = 0
    if len(ledger) and len(new):
        keys = set(zip(new.id_toko, new.id_bahan, new.tanggal_harga))
        in_keys = pd.Series([k in keys for k in zip(ledger.id_toko, ledger.id_bahan, ledger.tanggal_harga)], index=ledger.index)
        hit = ledger["aktif"].astype(str).eq("True") & in_keys
        superseded = int(hit.sum())
        ledger.loc[hit, "aktif"] = "False"
        ledger.loc[hit, "digantikan_oleh_batch"] = batch_id
    ledger = pd.concat([ledger, new], ignore_index=True)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger.to_csv(ledger_path, index=False)
    if review:
        rv = pd.DataFrame(review)
        if Path(review_path).exists():
            rv = pd.concat([pd.read_csv(review_path, dtype=str), rv.astype(str)], ignore_index=True)
        rv.to_csv(review_path, index=False)
    return {"batch_id": batch_id, "status": "DIIMPOR", "baris_baru": int(len(new)), "baris_review": len(review),
            "versi_digantikan": superseded, "total_baris_ledger": int(len(ledger))}


def active_view(ledger_path: Path) -> pd.DataFrame:
    ledger = pd.read_csv(ledger_path, dtype=str)
    return ledger[ledger["aktif"] == "True"].reset_index(drop=True)
