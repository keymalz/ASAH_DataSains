"""Audit dataset intent untuk tim Gen AI. Tidak melatih model. Hasil: reports/audit_intent.json + usulan pemisahan."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sultaf_ds import intent_audit as A  # noqa: E402

SEED = 20261204


def main() -> None:
    df = pd.read_csv(ROOT / "data" / "processed" / "intent_berlabel.csv")
    hasil = A.audit(df)
    rng = np.random.RandomState(SEED)
    acak = df.copy()
    acak["bagian"] = "latih"
    acak.loc[rng.choice(len(acak), round(0.2 * len(acak)), replace=False), "bagian"] = "uji"
    kel = A.pisah_per_kelompok(df, 0.2, SEED)
    hasil["pemisahan_acak_20pct"] = A.kebocoran_antar_bagian(acak)
    hasil["pemisahan_per_kelompok_template"] = A.kebocoran_antar_bagian(kel)
    hasil["uji_per_kelompok_jumlah_label"] = kel[kel["bagian"] == "uji"]["label"].value_counts().to_dict()
    hasil["n_uji_per_kelompok"] = int((kel["bagian"] == "uji").sum())
    hasil["memenuhi_min_contoh_eval"] = hasil["n_uji_per_kelompok"] >= A.MIN_CONTOH_EVAL
    hasil["label_tanpa_contoh_di_proposal_ae"] = ["urgent_stockout"]
    hasil["catatan"] = ("Data sintetis dari template. Kinerja di sini bukan kinerja lapangan. Pemisahan per kelompok adalah "
                        "USULAN untuk Gen AI; model Gen AI tidak dilatih ulang dan tidak diubah.")
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "audit_intent.json").write_text(
        json.dumps(hasil, ensure_ascii=False, indent=2, default=int) + "\n", encoding="utf-8", newline="\n")
    kel[["text", "label", "bagian"]].to_csv(ROOT / "outputs" / "integration" / "usulan_pemisahan_intent.csv", index=False,
                                            lineterminator="\n")
    print(json.dumps(hasil, ensure_ascii=False, indent=1, default=int))


if __name__ == "__main__":
    main()
