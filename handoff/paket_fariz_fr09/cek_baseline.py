"""Reproduksi baseline FR-09 di test set (BUKAN training model).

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
