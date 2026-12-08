"""Impor CSV *item belanja* (transaksi), pembaruan data untuk KPI.

Berbeda dengan ``client_import`` yang mengimpor HARGA PENAWARAN dan tidak mengubah KPI belanja.

Aturan:
* file tanpa kolom wajib atau tidak terbaca ditolak seluruhnya (``ValueError``);
* baris bermasalah ditolak dengan alasan, baris lain tetap bisa masuk; tidak ada nilai yang ditebak;
* kunci = ``request_item_id``. Isi sama dengan versi aktif -> dilewati. Isi berbeda -> versi lama
  dinonaktifkan (tidak dihapus). File yang sama diimpor ulang -> tidak mengubah apa pun;
* menerima nama kolom internal atau nama kontrak (``ALIAS_KONTRAK``);
* satu ledger tidak boleh mencampur data simulasi dan non-simulasi;
* ledger menyimpan asal batch (``batch_id``, ``sumber_data``, ``is_simulasi``).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import io
from pathlib import Path

import pandas as pd

from . import kpi

WAJIB = ["request_id", "request_item_id", "id_bahan", "satuan_baku", "waktu_permintaan", "kuantitas_diminta",
         "status", "kuantitas_dibeli", "harga_aktual_per_satuan", "total_biaya_aktual"]
OPSIONAL = ["id_toko_aktual", "alasan_ketidakpenuhan", "waktu_pembelian"]
ANGKA = ["kuantitas_diminta", "kuantitas_dibeli", "harga_aktual_per_satuan", "total_biaya_aktual"]
ISI = WAJIB + OPSIONAL
# nama kolom di kontrak "sultaf-analitik-ds" (PROPOSED) -> nama internal DS
ALIAS_KONTRAK = {"kode_bahan": "id_bahan", "satuan": "satuan_baku", "status_item": "status",
                 "alasan_tidak_penuh": "alasan_ketidakpenuhan",
                 "harga_beli_aktual_per_satuan": "harga_aktual_per_satuan", "kode_toko_aktual": "id_toko_aktual"}
META = ["batch_id", "file_sha256", "diimpor_pada", "sumber_data", "is_simulasi", "aktif", "digantikan_oleh_batch"]


def baca_csv(data: bytes) -> pd.DataFrame:
    try:
        raw = pd.read_csv(io.BytesIO(data), dtype=str, keep_default_na=False, comment=None)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as e:
        raise ValueError(f"file tidak bisa dibaca sebagai CSV UTF-8: {e}") from e
    ganda = [a for a, b in ALIAS_KONTRAK.items() if a in raw.columns and b in raw.columns]
    if ganda:
        raise ValueError(f"kolom ganda (nama kontrak dan nama internal sekaligus): {ganda}")
    raw = raw.rename(columns=ALIAS_KONTRAK)
    hilang = [c for c in WAJIB if c not in raw.columns]
    if hilang:
        raise ValueError(f"kolom wajib tidak ada: {hilang}")
    if raw.empty:
        raise ValueError("file tidak berisi baris data")
    for c in OPSIONAL:
        if c not in raw.columns:
            raw[c] = ""
    out = raw[ISI].apply(lambda s: s.str.strip())
    for c in ["waktu_permintaan", "waktu_pembelian"]:  # +07:00 = WIB, jam lokal dipertahankan
        out[c] = out[c].str.replace(r"[+]07:?00$", "", regex=True)
    return out


def periksa(raw: pd.DataFrame, katalog: pd.DataFrame, toko: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Pisahkan baris sah (sudah bertipe) dan baris ditolak (dengan ``alasan``)."""
    satuan = katalog.set_index("id_bahan")["satuan_baku"].to_dict()
    toko_sah = set(toko["id_toko"])
    ganda = set(raw.loc[raw["request_item_id"].duplicated(keep=False), "request_item_id"])
    sah, tolak = [], []
    for i, r in raw.iterrows():
        alasan = [f"{c} kosong" for c in ["request_id", "request_item_id"] if not r[c]]
        if r["request_item_id"] in ganda:
            alasan.append("request_item_id muncul lebih dari sekali di file")
        if r["id_bahan"] not in satuan:
            alasan.append("id_bahan tidak ada di katalog")
        elif r["satuan_baku"] != satuan[r["id_bahan"]]:
            alasan.append(f"satuan_baku harus '{satuan[r['id_bahan']]}'")
        waktu = pd.to_datetime(r["waktu_permintaan"], format="ISO8601", errors="coerce")
        if pd.isna(waktu) or waktu.tzinfo is not None:
            alasan.append("waktu_permintaan bukan format YYYY-MM-DD[ HH:MM] (waktu WIB; zona selain +07:00 ditolak)")
        baris = r.to_dict()
        for c in ANGKA:
            v = pd.to_numeric(r[c], errors="coerce") if r[c] else float("nan")
            if r[c] and pd.isna(v):
                alasan.append(f"{c} bukan angka: '{r[c]}'")
            baris[c] = float(v)
        if not baris["kuantitas_diminta"] > 0:
            alasan.append("kuantitas_diminta harus > 0")
        if r["id_toko_aktual"] and r["id_toko_aktual"] not in toko_sah:
            alasan.append("id_toko_aktual tidak dikenal")
        if not alasan:
            try:
                kpi.validasi_item(pd.DataFrame([baris]))
            except kpi.ItemDataError as e:
                alasan.append(str(e))
        if alasan:
            tolak.append(dict(baris_file=i + 2, request_item_id=r["request_item_id"], alasan="; ".join(alasan)))
        else:
            sah.append(baris)
    return (pd.DataFrame(sah, columns=ISI),
            pd.DataFrame(tolak, columns=["baris_file", "request_item_id", "alasan"]))


def _baca_ledger(path: Path) -> pd.DataFrame:
    if not Path(path).exists():
        return pd.DataFrame(columns=ISI + META)
    led = pd.read_csv(path, dtype=str, keep_default_na=False)
    for c in ANGKA:
        led[c] = pd.to_numeric(led[c], errors="coerce")
    return led


def _sidik(df: pd.DataFrame) -> pd.Series:
    """Representasi isi satu item untuk membandingkan versi (angka dinormalkan)."""
    d = df[ISI].copy()
    for c in ANGKA:
        d[c] = pd.to_numeric(d[c], errors="coerce").map(lambda v: "" if pd.isna(v) else f"{v:.6f}")
    return d.astype(str).agg("\x1f".join, axis=1)


def impor(data: bytes, nama_file: str, ledger_path: Path, katalog: pd.DataFrame, toko: pd.DataFrame,
          sumber_data: str, is_simulasi: bool, terapkan: bool = True, now: str | None = None) -> dict:
    """Validasi lalu (bila ``terapkan``) tulis ke ledger. Kembalikan ringkasan + baris ditolak."""
    if not sumber_data.strip():
        raise ValueError("sumber_data wajib diisi (asal batch)")
    sha = hashlib.sha256(data).hexdigest()
    batch_id = f"{Path(nama_file).stem}@{sha[:10]}"
    ledger = _baca_ledger(ledger_path)
    if len(ledger) and (ledger["is_simulasi"] != str(bool(is_simulasi))).any():
        raise ValueError("ledger ini berisi data dengan label simulasi berbeda; data simulasi dan "
                         "non-simulasi tidak boleh dicampur")
    sah, tolak = periksa(baca_csv(data), katalog, toko)
    hasil = {"batch_id": batch_id, "status": "PRATINJAU", "baris_sah": len(sah), "baris_ditolak": len(tolak),
             "item_baru": 0, "item_diperbarui": 0, "item_tidak_berubah": 0, "ditolak": tolak}
    if (ledger["file_sha256"] == sha).any():
        hasil["status"] = "SUDAH_DIIMPOR"
        return hasil

    aktif = ledger[ledger["aktif"] == "True"]
    lama = dict(zip(aktif["request_item_id"], _sidik(aktif))) if len(aktif) else {}
    sidik = _sidik(sah) if len(sah) else pd.Series(dtype=str)
    ada = sah["request_item_id"].isin(list(lama))
    sama = pd.Series([lama.get(k) == s for k, s in zip(sah["request_item_id"], sidik)], index=sah.index, dtype=bool)
    hasil.update(item_baru=int((~ada).sum()), item_diperbarui=int((ada & ~sama).sum()),
                 item_tidak_berubah=int(sama.sum()))
    tulis = sah[~sama]
    if not terapkan:
        return hasil
    if tulis.empty:
        hasil["status"] = "TIDAK_ADA_PERUBAHAN"
        return hasil

    ganti = (ledger["aktif"] == "True") & ledger["request_item_id"].isin(tulis["request_item_id"])
    ledger.loc[ganti, "aktif"] = "False"
    ledger.loc[ganti, "digantikan_oleh_batch"] = batch_id
    baru = tulis.assign(batch_id=batch_id, file_sha256=sha,
                        diimpor_pada=now or dt.datetime.now().isoformat(timespec="seconds"),
                        sumber_data=sumber_data.strip(), is_simulasi=str(bool(is_simulasi)), aktif="True",
                        digantikan_oleh_batch="")
    semua = baru if ledger.empty else pd.concat([ledger, baru], ignore_index=True)
    Path(ledger_path).parent.mkdir(parents=True, exist_ok=True)
    semua.to_csv(ledger_path, index=False)
    hasil["status"] = "DIIMPOR"
    return hasil


def item_aktif(ledger_path: Path, katalog: pd.DataFrame) -> pd.DataFrame:
    """Versi aktif tiap item, dilengkapi nama & kategori dari katalog."""
    led = _baca_ledger(ledger_path)
    led = led[led["aktif"] == "True"]
    info = katalog[["id_bahan", "nama_bahan", "kategori"]]
    out = led.merge(info, on="id_bahan", how="left")
    for c in OPSIONAL:
        out[c] = out[c].replace("", None)
    return out.reset_index(drop=True)
