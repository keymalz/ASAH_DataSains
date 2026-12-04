"""Bangun paket dataset untuk Fariz (FR-09) dan Full-stack dari output pipeline DS.

Jalankan setelah `python run_pipeline.py`:
    python scripts/build_paket_tim.py                 # kedua paket + zip
    python scripts/build_paket_tim.py --paket fariz   # hanya satu
    python scripts/build_paket_tim.py --no-zip

Semua data SINTETIS/SIMULASI. Script hanya menyalin & memformat ulang output DS: tidak melatih
model, tidak mengubah data/processed, tidak menyentuh kode atau database Full-stack.
Paket AI Engineer dibangun terpisah oleh scripts/build_paket_ai_engineer.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sultaf_ds.outputs import FR09_FITUR, FR09_TARGET  # noqa: E402

VERSI = "0.1.0"
LABEL = "DATA SINTETIS/SIMULASI untuk development/demo, bukan data Sultaf"
HANDOFF = ROOT / "handoff"


def kosongkan(out: Path) -> None:
    """Hapus isi folder paket (foldernya sendiri dibiarkan; di Windows bisa sedang dipakai proses lain)."""
    out.mkdir(parents=True, exist_ok=True)
    for p in out.iterdir():
        shutil.rmtree(p) if p.is_dir() else p.unlink()


def salin_csv(src: Path, out: Path, rel: str, kolom: list[str] | None = None) -> pd.DataFrame:
    df = pd.read_csv(src, comment="#") if src.suffix == ".csv" else None
    if kolom:
        df = df[kolom]
    if "label_data" not in df.columns:
        df = df.assign(label_data=LABEL)
    p = out / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(p, index=False, lineterminator="\n")
    return df


def salin_file(src: Path, out: Path, rel: str) -> None:
    p = out / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(src.read_bytes().replace(b"\r\n", b"\n"))


def tulis_teks(teks: str, out: Path, rel: str) -> None:
    p = out / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(teks, encoding="utf-8", newline="\n")


# --------------------------------------------------------------------------- Fariz

LOADER_FARIZ = '''"""Loader mandiri dataset FR-09 (tanpa dependensi ke repo DS). Butuh pandas.

    from muat_fr09 import muat_split
    X_tr, y_tr, info_tr = muat_split("01_dataset/fr09_kuantitas_mingguan.csv", "train")
    X_te, y_te, info_te = muat_split("01_dataset/fr09_kuantitas_mingguan.csv", "test")

X hanya berisi kolom allowlist. Meminta kolom lain -> ValueError.
Baris minggu tidak lengkap tidak pernah dikembalikan. Salinan dari data_science/src/sultaf_ds/fr09_loader.py.
"""

import pandas as pd

FITUR_DIIZINKAN = {fitur!r}
TARGET = {target!r}
KOLOM_INFO = ("id_bahan", "minggu", "satuan_baku")


def cek_fitur(kolom):
    kolom = list(kolom)
    terlarang = [c for c in kolom if c not in FITUR_DIIZINKAN]
    if terlarang:
        raise ValueError(f"Kolom tidak boleh dipakai sebagai fitur FR-09: {{terlarang}} (lihat 02_spesifikasi/fr09_spesifikasi.json)")
    return kolom


def muat_split(path, split, fitur=FITUR_DIIZINKAN):
    if split not in ("train", "test"):
        raise ValueError(f"split harus 'train' atau 'test', bukan {{split!r}}")
    fitur = cek_fitur(fitur)
    df = pd.read_csv(path)
    d = df[df["split"] == split].reset_index(drop=True)
    if not d["minggu_lengkap"].astype(bool).all():
        raise ValueError("Ada minggu tidak lengkap di split train/test")
    return d[fitur].copy(), d[TARGET].copy(), d[list(KOLOM_INFO)].copy()
'''

CEK_BASELINE = '''"""Reproduksi baseline FR-09 di test set (BUKAN training model).

    python cek_baseline.py
Hasilnya harus sama dengan 02_spesifikasi/baseline_test.csv. Model LR/Decision Tree = pekerjaan Fariz.
"""

import numpy as np
import pandas as pd

from muat_fr09 import muat_split

PATH = "01_dataset/fr09_kuantitas_mingguan.csv"
X, y, info = muat_split(PATH, "test")
hasil = []
for nama, pred in [("naif_minggu_lalu", X["lag_1"]), ("rata2_4_minggu", X["rata2_4_minggu_sebelumnya"])]:
    for satuan, idx in info.groupby("satuan_baku").groups.items():
        m = pred.loc[idx].notna()
        e = (y.loc[idx][m] - pred.loc[idx][m])
        hasil.append(dict(satuan_baku=satuan, baseline=nama, n_baris_test=int(m.sum()),
                          MAE=round(float(e.abs().mean()), 1), RMSE=round(float(np.sqrt((e ** 2).mean())), 1),
                          rata2_target=round(float(y.loc[idx][m].mean()), 1)))
print(pd.DataFrame(hasil).sort_values(["satuan_baku", "baseline"]).to_string(index=False))
'''


def paket_fariz() -> dict:
    out = HANDOFF / "paket_fariz_fr09"
    kosongkan(out)
    ds = salin_csv(ROOT / "outputs/fr09/fr09_kuantitas_mingguan.csv", out, "01_dataset/fr09_kuantitas_mingguan.csv")
    salin_file(ROOT / "outputs/fr09/fr09_spesifikasi.json", out, "02_spesifikasi/fr09_spesifikasi.json")
    salin_csv(ROOT / "outputs/fr09/baseline_test.csv", out, "02_spesifikasi/baseline_test.csv")
    salin_csv(ROOT / "reports/audit_kebocoran_fr09.csv", out, "02_spesifikasi/audit_kebocoran_fr09.csv")
    salin_csv(ROOT / "data/processed/katalog_bahan.csv", out, "03_konteks/katalog_bahan.csv",
              ["id_bahan", "nama_bahan", "satuan_baku", "dimensi_satuan", "kategori"])
    salin_file(ROOT / "data/simulation/asumsi_simulasi.json", out, "03_konteks/asumsi_simulasi.json")
    tulis_teks(LOADER_FARIZ.format(fitur=tuple(FR09_FITUR), target=FR09_TARGET), out, "muat_fr09.py")
    tulis_teks(CEK_BASELINE, out, "cek_baseline.py")
    return dict(
        baris=len(ds), bahan=int(ds.id_bahan.nunique()), minggu=int(ds.minggu.nunique()),
        split=ds.split.value_counts().to_dict(),
        kosong={c: int(ds[c].isna().sum()) for c in ["lag_1", "lag_2", "rata2_4_minggu_sebelumnya",
                                                     "harga_median_penawaran_minggu_lalu"]},
        target_nol_pct=round(float((ds[FR09_TARGET] == 0).mean() * 100), 1),
        test_per_satuan=ds[ds.split == "test"].satuan_baku.value_counts().to_dict(),
    )


# ----------------------------------------------------------------------- Full-stack

def paket_fullstack() -> dict:
    out = HANDOFF / "paket_fullstack"
    kosongkan(out)
    proc = ROOT / "data/processed"
    kat = salin_csv(proc / "katalog_bahan.csv", out, "01_master/katalog_bahan.csv",
                    ["id_bahan", "nama_bahan", "alias_nama", "spesifikasi", "satuan_baku", "dimensi_satuan", "kategori"])
    toko = salin_csv(proc / "toko.csv", out, "01_master/toko.csv",
                     ["id_toko", "nama_toko", "tipe_toko", "alamat", "kecamatan", "kab_kota", "link_maps"])
    salin_csv(proc / "resep_standar.csv", out, "01_master/resep_standar.csv",
              ["recipe_id", "nama_menu", "porsi_dasar", "satuan_porsi"])
    salin_csv(proc / "komposisi_resep.csv", out, "01_master/komposisi_resep.csv",
              ["recipe_id", "id_bahan", "jumlah_untuk_porsi_dasar", "satuan", "jumlah_sumber", "satuan_sumber", "flag_cleaning"])

    # Usulan pemetaan ke tabel API-test (CSV, bukan SQL): kolom yang DS tidak punya dibiarkan kosong.
    assert kat.nama_bahan.is_unique and toko.nama_toko.is_unique   # barang.nama & toko.nama UNIQUE di API-test
    pen = pd.read_csv(proc / "penawaran_terkini.csv")
    b = pd.DataFrame(dict(kode_sumber=kat.id_bahan, nama=kat.nama_bahan, jenis=kat.kategori, satuan=kat.satuan_baku))
    t = pd.DataFrame(dict(kode_sumber=toko.id_toko, nama=toko.nama_toko, jenis=toko.tipe_toko, telp=""))
    bt = pen[["id_bahan", "id_toko"]].drop_duplicates().rename(columns={"id_bahan": "kode_bahan", "id_toko": "kode_toko"})
    for df, rel in [(b, "barang.csv"), (t, "toko.csv"), (bt, "barang_dan_toko.csv")]:
        p = out / "02_usulan_seed_api_test" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        df.assign(status="PROPOSED", label_data=LABEL).to_csv(p, index=False, lineterminator="\n")

    salin_csv(proc / "penawaran_terkini.csv", out, "03_harga/penawaran_terkini.csv",
              ["id_toko", "id_bahan", "nama_toko", "nama_bahan", "tanggal_observasi_terakhir",
               "ketersediaan_observasi_terakhir", "status_harga", "is_fallback_historis", "tanggal_harga",
               "umur_harga_hari", "harga_per_satuan", "satuan_harga", "harga_per_satuan_baku", "satuan_baku",
               "ketersediaan_saat_harga", "catatan_harga"])
    riw = salin_csv(proc / "riwayat_penawaran.csv", out, "03_harga/riwayat_penawaran.csv")
    his = salin_csv(ROOT / "data/simulation/histori_belanja_simulasi.csv", out, "04_transaksi_simulasi/histori_belanja_simulasi.csv")
    salin_file(ROOT / "data/simulation/asumsi_simulasi.json", out, "04_transaksi_simulasi/asumsi_simulasi.json")

    integ = ROOT / "outputs/integration"
    for f in sorted(integ.iterdir()):
        if f.suffix == ".json":
            salin_file(f, out, f"05_output_dashboard/{f.name}")
        elif f.suffix == ".csv":
            salin_csv(f, out, f"05_output_dashboard/csv/{f.name}")
    salin_file(ROOT / "contracts/KONTRAK_DATA_ANALITIK.md", out, "06_kontrak/KONTRAK_DATA_ANALITIK.md")
    for f in sorted((ROOT / "contracts/contoh").glob("*.json")):
        salin_file(f, out, f"06_kontrak/contoh/{f.name}")
    salin_file(ROOT / "reports/data_dictionary.md", out, "06_kontrak/data_dictionary.md")
    salin_file(HANDOFF / "FULLSTACK_HANDOFF.md", out, "06_kontrak/FULLSTACK_HANDOFF.md")
    return dict(
        bahan=len(kat), toko=len(toko), pasangan_barang_toko=len(bt), penawaran_terkini=len(pen),
        riwayat_penawaran=len(riw), item_simulasi=len(his),
        permintaan_simulasi=int(his.request_id.nunique()) if "request_id" in his else None,
        status_item=his.status.value_counts().to_dict(),
    )


# --------------------------------------------------------------------------- umum

def finalisasi(nama: str, ringkas: dict, zip_: bool) -> None:
    out = HANDOFF / nama
    readme = HANDOFF / f"{nama.upper()}_README.md"
    (out / "README.md").write_text(readme.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    files = []
    for p in sorted(out.rglob("*")):
        if p.is_file():
            rel = p.relative_to(out).as_posix()
            n = sum(1 for _ in p.open(encoding="utf-8")) - 1 if p.suffix == ".csv" else None
            files.append(dict(file=rel, bytes=p.stat().st_size, baris_data=n,
                              sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    man = dict(paket=nama, versi=VERSI, label_data=LABEL,
               sumber="data_science/ run_pipeline.py (branch ds/kemal-data-audit)", ringkasan=ringkas, files=files)
    (out / "MANIFEST.json").write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(nama, json.dumps(ringkas, ensure_ascii=False, indent=2))
    if zip_:
        z = HANDOFF / f"{nama}_v{VERSI}.zip"
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
            for p in sorted(out.rglob("*")):
                if p.is_file():
                    f.write(p, Path(nama) / p.relative_to(out))
        print(f"zip: {z} ({z.stat().st_size / 1024:.0f} KiB)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--paket", choices=["fariz", "fullstack", "semua"], default="semua")
    ap.add_argument("--no-zip", action="store_true")
    a = ap.parse_args()
    if a.paket in ("fariz", "semua"):
        finalisasi("paket_fariz_fr09", paket_fariz(), not a.no_zip)
    if a.paket in ("fullstack", "semua"):
        finalisasi("paket_fullstack", paket_fullstack(), not a.no_zip)


if __name__ == "__main__":
    main()
