"""Review DS atas eksperimen FR-09 milik Fariz (commit 1f36684). TIDAK melatih model.

    python scripts/review_fr09_fariz.py

Membaca prediksi_test.csv milik Fariz + dataset paket, lalu menghitung:
1. MAE baseline vs model per satuan (cek silang dengan laporan);
2. selang bootstrap selisih MAE (model - baseline rata-rata 4 minggu), resampling per MINGGU;
3. median MAE relatif per bahan untuk BASELINE di jendela validasi Fariz (pembanding yang belum ada);
4. berapa bahan yang membuat metrik relatif itu rapuh (rata-rata target 0).

Angka test di sini hanya untuk menilai kesimpulan, BUKAN untuk memilih atau menyetel model.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PAKET = ROOT / "handoff" / "paket_fariz_fr09"
OUT = ROOT / "reports"
LABEL = "DATA SIMULASI/DEMO - bukan data operasional atau keuangan Sultaf Restaurant"
BASE = {"naif_minggu_lalu": "lag_1", "rata2_4_minggu": "rata2_4_minggu_sebelumnya"}
SEED, N_BOOT = 20261208, 5000


def rel_mae_per_bahan(d: pd.DataFrame, kolom: str) -> pd.Series:
    """MAE bahan / rata-rata target bahan (definisi sama dengan skrip Fariz)."""
    g = d.assign(err=(d.y - d[kolom]).abs()).groupby("id_bahan")
    return g.err.mean() / g.y.mean().clip(lower=1e-9)


def main() -> None:
    data = pd.read_csv(PAKET / "01_dataset" / "fr09_kuantitas_mingguan.csv").rename(
        columns={"target_kuantitas_diminta": "y"})
    pred = pd.read_csv(PAKET / "hasil_eksperimen" / "prediksi_test.csv")
    test = data[data.split == "test"].merge(
        pred[["id_bahan", "minggu", "target_aktual", "prediksi_lr", "prediksi_dt"]],
        on=["id_bahan", "minggu"], how="left", validate="one_to_one")
    assert test.prediksi_dt.notna().all() and np.allclose(test.y, test.target_aktual), "prediksi tidak sejajar dengan data"
    for nama, kolom in BASE.items():
        test[nama] = test[kolom]
    model = [*BASE, "prediksi_lr", "prediksi_dt"]

    rng = np.random.default_rng(SEED)
    baris = []
    for satuan, d in test.groupby("satuan_baku"):
        minggu = d.minggu.unique()
        idx_minggu = {m: np.flatnonzero(d.minggu.to_numpy() == m) for m in minggu}
        sampel = [np.concatenate([idx_minggu[m] for m in rng.choice(minggu, len(minggu))]) for _ in range(N_BOOT)]
        err = {m: (d.y - d[m]).abs().to_numpy() for m in model}
        for m in model:
            r = dict(satuan_baku=satuan, prediktor=m, n=len(d), n_minggu=len(minggu), mae=round(err[m].mean(), 1))
            if m != "rata2_4_minggu":
                selisih = err[m] - err["rata2_4_minggu"]
                boot = np.array([selisih[s].mean() for s in sampel])
                lo, hi = np.percentile(boot, [2.5, 97.5])
                r.update(selisih_mae_vs_rata4=round(selisih.mean(), 1), ci95_bawah=round(lo, 1), ci95_atas=round(hi, 1),
                         kesimpulan=("lebih baik" if hi < 0 else "lebih buruk" if lo > 0 else "tidak bisa dibedakan"))
            baris.append(r)
    hasil = pd.DataFrame(baris).assign(label_data=LABEL)
    hasil.to_csv(OUT / "review_fr09_selisih_mae.csv", index=False, lineterminator="\n")

    # Jendela validasi Fariz: 8 minggu terakhir train
    train = data[data.split == "train"]
    val_minggu = sorted(train.minggu.unique())[-8:]
    val = train[train.minggu.isin(val_minggu)].copy()
    for nama, kolom in BASE.items():
        val[nama] = val[kolom]
    fariz = pd.read_csv(PAKET / "hasil_eksperimen" / "hasil_validasi.csv")
    rel = [dict(jendela="validasi", prediktor=n, median_mae_relatif=round(float(rel_mae_per_bahan(val, n).median()), 4))
           for n in BASE]
    rel += [dict(jendela="validasi", prediktor=r.model, median_mae_relatif=round(r.median_MAE_relatif_per_bahan, 4))
            for r in fariz.itertuples()]
    rel += [dict(jendela="test", prediktor=n, median_mae_relatif=round(float(rel_mae_per_bahan(test, n).median()), 4))
            for n in model]
    rel = pd.DataFrame(rel).assign(label_data=LABEL)
    rel.to_csv(OUT / "review_fr09_mae_relatif.csv", index=False, lineterminator="\n")

    nol_val = int((val.groupby("id_bahan").y.mean() == 0).sum())
    nol_test = int((test.groupby("id_bahan").y.mean() == 0).sum())
    print(hasil.drop(columns="label_data").to_string(index=False))
    print(rel.drop(columns="label_data").to_string(index=False))
    print(f"bahan dengan rata-rata target 0: validasi {nol_val}/{val.id_bahan.nunique()}, "
          f"test {nol_test}/{test.id_bahan.nunique()}")


if __name__ == "__main__":
    main()
