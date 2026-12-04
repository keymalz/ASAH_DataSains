"""Enrichment referensi dan konfigurasi: dipisah dari cleaning.

Cleaning (``cleaning.py``) hanya memakai workbook mentah. Atribut yang TIDAK
ada di workbook mentah ditambahkan di sini, dari file di ``config/``:

* ``enrichment_katalog.csv``: kategori bahan.
* ``enrichment_toko.csv``: tipe toko dan alamat publik.

Keduanya diekstrak dari workbook referensi v1 oleh
``scripts/build_enrichment_from_v1.py`` (disetujui supervisor, Phase 2) dan
asal-usulnya dicatat di ``config/PROVENANCE.json``. Runtime pipeline TIDAK
membaca v1; bila file config hilang, pipeline berhenti dengan pesan jelas.

``konversi_khusus.csv`` berisi faktor kemasan (mis. kg telur -> butir). Hanya
baris dengan ``status_persetujuan == DISETUJUI`` dan ``sumber`` terisi yang
dipakai, sehingga faktor tebakan tidak bisa masuk diam-diam.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

REQUIRED = {
    "enrichment_katalog.csv": ["id_bahan", "kategori", "sumber_enrichment"],
    "enrichment_toko.csv": ["id_toko", "tipe_toko", "alamat", "kecamatan", "kab_kota", "sumber_alamat"],
    "konversi_khusus.csv": ["id_bahan", "dari_satuan", "ke_satuan", "faktor", "sumber", "status_persetujuan"],
}
TOKO_ATTR = ["tipe_toko", "alamat", "kecamatan", "kab_kota", "sumber_alamat"]


class ConfigError(RuntimeError):
    """File konfigurasi wajib hilang atau formatnya salah."""


def _sha256(path: Path) -> str:
    """sha256 isi teks dengan akhir baris dinormalisasi (git di Windows bisa mengubah LF -> CRLF)."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load(config_dir: Path) -> dict[str, pd.DataFrame]:
    config_dir = Path(config_dir)
    out = {}
    for name, cols in REQUIRED.items():
        path = config_dir / name
        if not path.exists():
            hint = (" Jalankan: python scripts/build_enrichment_from_v1.py (butuh data/reference/v1)."
                    if name.startswith("enrichment") else "")
            raise ConfigError(f"File konfigurasi wajib tidak ada: {path}.{hint}")
        df = pd.read_csv(path, dtype=str, comment="#")
        missing = [c for c in cols if c not in df.columns]
        if missing:
            raise ConfigError(f"{name} kekurangan kolom {missing}; kolom yang ada: {list(df.columns)}")
        out[name.removesuffix(".csv")] = df
    return out


def approved_conversions(konversi: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Pisahkan faktor kemasan yang boleh dipakai dari yang ditolak."""
    k = konversi.copy()
    k["faktor_num"] = pd.to_numeric(k["faktor"], errors="coerce")
    ok = (k["status_persetujuan"].fillna("").str.strip().str.upper() == "DISETUJUI") \
        & k["sumber"].fillna("").str.strip().ne("") & (k["faktor_num"] > 0)
    return k[ok], k[~ok]


def apply_katalog(katalog: pd.DataFrame, enrich: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Tambah ``kategori`` + ``sumber_kategori``. Mengembalikan id yang tidak punya kategori."""
    e = enrich[["id_bahan", "kategori", "sumber_enrichment"]].rename(columns={"sumber_enrichment": "sumber_kategori"})
    if e["id_bahan"].duplicated().any():
        raise ConfigError("enrichment_katalog.csv punya id_bahan ganda")
    d = katalog.merge(e, on="id_bahan", how="left", validate="one_to_one")
    missing = d.loc[d["kategori"].isna(), "id_bahan"].tolist()
    return d, missing


def apply_toko(toko: pd.DataFrame, enrich: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    if enrich["id_toko"].duplicated().any():
        raise ConfigError("enrichment_toko.csv punya id_toko ganda")
    d = toko.merge(enrich[["id_toko", *TOKO_ATTR]], on="id_toko", how="left", validate="one_to_one")
    missing = d.loc[d["tipe_toko"].isna(), "id_toko"].tolist()
    return d, missing


def without_enrichment_katalog(katalog: pd.DataFrame) -> pd.DataFrame:
    return katalog.assign(kategori=None, sumber_kategori=None)


def without_enrichment_toko(toko: pd.DataFrame) -> pd.DataFrame:
    return toko.assign(**{c: None for c in TOKO_ATTR})


def provenance(config_dir: Path) -> dict:
    """Hash file config yang dipakai run ini + isi PROVENANCE.json (jika ada)."""
    config_dir = Path(config_dir)
    files = {name: _sha256(config_dir / name) for name in REQUIRED if (config_dir / name).exists()}
    manifest_path = config_dir / "PROVENANCE.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else None
    mismatch = []
    if manifest:
        for name, info in manifest.get("file", {}).items():
            if name in files and info.get("sha256") != files[name]:
                mismatch.append(name)
    return {"sha256_config": files, "manifest": manifest, "file_berubah_sejak_manifest": mismatch}
