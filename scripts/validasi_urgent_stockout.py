"""Validasi usulan urgent_stockout memakai KODE LATIH ASLI Gen AI (tools/train_intent.py), tanpa mengubahnya.

Butuh klon baca-saja Asah_AE di ``SULTAF_AE_DIR``. Skrip mengganti dua konstanta modul (LABELS, OUT) ke berkas sementara,
sehingga tidak ada berkas milik Gen AI yang berubah dan tidak ada model mereka yang tertimpa.

Tiga hal diukur, semuanya SINTETIS:
  A. dasar   : data Gen AI apa adanya (578 + 80 urgent dari kode mereka) -> latih -> ukur pada tantangan beku.
  B. tambahan: A + 60 kalimat usulan DS -> latih ulang -> ukur pada tantangan beku YANG SAMA.
  C. uji sendiri Gen AI (split mereka) sebelum/sesudah, untuk memastikan tambahan tidak merusak kelas lain.
Tantangan beku TIDAK pernah ikut latih. Ditulis oleh DS yang sama dengan data tambahan, jadi hasilnya cenderung optimistis.
"""

import csv
import importlib.util
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import joblib

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "outputs" / "integration" / "gen_ai"
sys.path.insert(0, str(ROOT / "scripts"))


def muat_modul_latih(ae: Path):
    spec = importlib.util.spec_from_file_location("train_intent_ae", ae / "tools" / "train_intent.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def baca(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def latih(ae: Path, labels_csv: Path, out: Path) -> dict:
    m = muat_modul_latih(ae)
    m.LABELS, m.OUT = labels_csv, out
    m.main()
    return json.loads((out / "report.json").read_text("utf-8"))


def ukur_tantangan(out: Path, tantangan: list[dict], model: str) -> dict:
    mdl = joblib.load(out / f"{model}.joblib")
    pred = mdl.predict([r["text"] for r in tantangan])
    urg = [(r, p) for r, p in zip(tantangan, pred) if r["intent_ae_usulan"] == "urgent_stockout"]
    neg = [(r, p) for r, p in zip(tantangan, pred) if r["intent_ae_usulan"] != "urgent_stockout"]
    tp = sum(p == "urgent_stockout" for _, p in urg)
    fp = sum(p == "urgent_stockout" for _, p in neg)
    salah = {}
    for _, p in urg:
        if p != "urgent_stockout":
            salah[p] = salah.get(p, 0) + 1
    return {"model": model, "urgent_n": len(urg), "urgent_benar": tp, "recall_urgent": round(tp / len(urg), 3),
            "pengecoh_n": len(neg), "pengecoh_salah_dianggap_urgent": fp,
            "presisi_urgent": round(tp / (tp + fp), 3) if tp + fp else None,
            "urgent_salah_menjadi": salah,
            "pengecoh_benar": sum(p == r["intent_ae_usulan"] for r, p in neg),
            "pengecoh_salah": [{"teks": r["text"], "seharusnya": r["intent_ae_usulan"], "diprediksi": p}
                               for r, p in neg if p != r["intent_ae_usulan"]],
            "urgent_terlewat": [r["text"] for r, p in urg if p != "urgent_stockout"]}


def main() -> int:
    ae = Path(os.environ.get("SULTAF_AE_DIR", ""))
    if not (ae / "tools" / "train_intent.py").exists():
        print("Isi SULTAF_AE_DIR dengan klon baca-saja Asah_AE", file=sys.stderr)
        return 2
    asli = baca(ae / "docs" / "intent-labels-oktavian-proposal.csv")
    tambah = baca(GEN / "urgent_stockout_tambahan_v2.csv")
    tantang = baca(GEN / "urgent_stockout_tantangan_beku.csv")
    hasil = {"catatan": "SINTETIS; tantangan ditulis DS yang sama dengan data tambahan (optimistis); bukan klaim akurasi lapangan",
             "ae_commit": os.environ.get("SULTAF_AE_COMMIT", "tidak dicatat"), "jumlah": {
                 "proposal_ae": len(asli), "tambahan_ds": len(tambah), "tantangan_beku": len(tantang)}}
    tmp = Path(tempfile.mkdtemp(prefix="validasi_urgent_"))
    try:
        gabung = tmp / "gabungan.csv"
        kolom = list(asli[0].keys())
        with gabung.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=kolom, extrasaction="ignore")
            w.writeheader()
            w.writerows(asli + tambah)
        for nama, csv_in in [("A_dasar", ae / "docs" / "intent-labels-oktavian-proposal.csv"), ("B_dengan_tambahan_ds", gabung)]:
            out = tmp / nama
            rep = latih(ae, csv_in, out)
            hasil[nama] = {
                "train": rep["train_count"], "test": rep["test_count"], "train_labels": rep["train_labels"],
                "test_labels": rep["test_labels"], "group_overlap": rep["group_overlap"],
                "uji_split_gen_ai": {n: {"macro_f1": round(m["macro_f1"], 3),
                                         "recall_urgent": round(m["classification_report"]["urgent_stockout"]["recall"], 3)}
                                     for n, m in rep["models"].items()},
                "tantangan_beku": {n: ukur_tantangan(out, tantang, n) for n in rep["models"]}}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    (ROOT / "reports" / "validasi_urgent_stockout.json").write_text(
        json.dumps(hasil, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(hasil, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
