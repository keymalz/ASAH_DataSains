r"""Ekstrak enrichment (kategori bahan, atribut toko) dari workbook referensi v1 ke config/.

Dipakai SEKALI untuk membuat config/enrichment_*.csv, dan bisa diulang untuk membuktikan asal-usulnya:

    .venv\Scripts\python scripts\build_enrichment_from_v1.py --check   # bandingkan dengan file config yang ada
    .venv\Scripts\python scripts\build_enrichment_from_v1.py --write   # tulis ulang config + PROVENANCE.json

Persetujuan: supervisor Phase 2 menyetujui pemakaian v1 untuk enrichment kategori bahan dan atribut
supplier dengan syarat dependensi dan provenance terdokumentasi. Runtime pipeline TIDAK membaca v1.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
V1 = ROOT / "data/reference/dataset_sintetis_sultaf_jogja_v1.xlsx"
CONFIG = ROOT / "config"
SUMBER_KAT = "dataset_sintetis_sultaf_jogja_v1.xlsx sheet katalog_bahan (atribut tidak ada di workbook mentah)"
TOKO_COLS = ["id_toko", "tipe_toko", "alamat", "kecamatan", "kab_kota", "sumber_alamat"]
LABEL = {
    "enrichment_katalog.csv": "# DATA SINTETIS: kategori bahan diekstrak dari workbook sintetis v1 (bukan data Sultaf). Asal-usul: config/PROVENANCE.json\n",
    "enrichment_toko.csv": "# DATA DEMO: nama & alamat toko dari sumber publik (belum dicek lapangan); dipakai bersama harga/stok SINTETIS. Asal-usul: config/PROVENANCE.json\n",
}


def _norm_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def extract(v1: Path) -> dict[str, pd.DataFrame]:
    kat = pd.read_excel(v1, sheet_name="katalog_bahan", dtype=str)[["id_bahan", "kategori"]]
    kat = kat.assign(sumber_enrichment=SUMBER_KAT).sort_values("id_bahan").reset_index(drop=True)
    toko = pd.read_excel(v1, sheet_name="toko", dtype=str)[TOKO_COLS].sort_values("id_toko").reset_index(drop=True)
    return {"enrichment_katalog.csv": kat, "enrichment_toko.csv": toko}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--write", action="store_true")
    ap.add_argument("--v1", type=Path, default=V1)
    args = ap.parse_args()
    if not args.v1.exists():
        print(f"v1 tidak ditemukan: {args.v1}")
        return 2
    frames = extract(args.v1)
    if args.check:
        ok = True
        for name, df in frames.items():
            cur = pd.read_csv(CONFIG / name, dtype=str, comment="#").sort_values(df.columns[0]).reset_index(drop=True)
            same = cur.fillna("").equals(df.fillna(""))
            ok &= same
            print(f"{name}: {'SAMA dengan ekstraksi v1' if same else 'BERBEDA dari ekstraksi v1'} ({len(df)} baris)")
        return 0 if ok else 1
    for name, df in frames.items():
        (CONFIG / name).write_text(LABEL[name] + df.to_csv(index=False, lineterminator="\n"), encoding="utf-8")
    manifest = {
        "keterangan": "Asal-usul file config yang dipakai pipeline. sha256 dihitung dengan akhir baris dinormalisasi ke LF.",
        "persetujuan": "Supervisor Phase 2 (4 Des 2026): v1 boleh dipakai untuk enrichment kategori bahan & atribut supplier; "
                       "konversi kemasan tebakan DITOLAK.",
        "sumber_v1": {"file": args.v1.name, "sha256": hashlib.sha256(args.v1.read_bytes()).hexdigest(),
                      "sheet_dipakai": {"katalog_bahan": ["id_bahan", "kategori"], "toko": TOKO_COLS}},
        "dibuat_oleh": "scripts/build_enrichment_from_v1.py --write",
        "dibuat_pada": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "file": {
            "enrichment_katalog.csv": {"baris": len(frames["enrichment_katalog.csv"]), "sumber": "v1 katalog_bahan",
                                       "sha256": _norm_sha(CONFIG / "enrichment_katalog.csv")},
            "enrichment_toko.csv": {"baris": len(frames["enrichment_toko.csv"]), "sumber": "v1 toko (alamat dari sumber publik, belum dicek lapangan)",
                                    "sha256": _norm_sha(CONFIG / "enrichment_toko.csv")},
            "konversi_khusus.csv": {"baris": 0, "sumber": "ditulis manual; kosong sampai ada faktor kemasan bersumber & DISETUJUI",
                                    "sha256": _norm_sha(CONFIG / "konversi_khusus.csv")},
        },
    }
    (CONFIG / "PROVENANCE.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("config/enrichment_*.csv dan config/PROVENANCE.json ditulis")
    return 0


if __name__ == "__main__":
    sys.exit(main())
