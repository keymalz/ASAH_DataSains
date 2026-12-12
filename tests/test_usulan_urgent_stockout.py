"""Kebersihan data usulan urgent_stockout: skema, label, duplikat, kebocoran ke tantangan beku, dan keluarga utuh."""

import csv
import sys
import unittest
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from sultaf_ds import intent_audit as A  # noqa: E402
import susun_usulan_urgent_stockout as S  # noqa: E402

GEN = ROOT / "outputs" / "integration" / "gen_ai"
KOLOM_AE = ["row_id", "text", "label_ds_asli", "intent_ae_usulan", "in_scope_usulan", "butuh_konteks_draft", "alasan",
            "status", "is_synthetic"]
LABEL_AE = {"procurement_request", "supplier_inquiry", "general_faq", "urgent_stockout", "out_of_scope"}


def baca(nama):
    with (GEN / nama).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class TestUsulanUrgent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tambah = baca("urgent_stockout_tambahan_v2.csv")
        cls.tantang = baca("urgent_stockout_tantangan_beku.csv")
        cls.ds = pd.read_csv(ROOT / "data" / "processed" / "intent_berlabel.csv")

    def test_berkas_sama_dengan_hasil_pembangkit(self):
        t, c = S.susun()
        self.assertEqual([r["text"] for r in self.tambah], [r["text"] for r in t])
        self.assertEqual([r["text"] for r in self.tantang], [r["text"] for r in c])

    def test_skema_kompatibel_dengan_loader_gen_ai(self):
        for rows in (self.tambah, self.tantang):
            self.assertEqual(list(rows[0])[:9], KOLOM_AE)          # loader mereka membaca kolom berdasarkan nama
            self.assertTrue(all(r["intent_ae_usulan"] in LABEL_AE for r in rows))
            self.assertTrue(all(r["is_synthetic"] == "True" and r["status"] == S.STATUS for r in rows))
            self.assertTrue(all(r["text"].strip() for r in rows))

    def test_jumlah_dan_komposisi(self):
        self.assertEqual(len(self.tambah), 60)
        self.assertTrue(all(r["intent_ae_usulan"] == "urgent_stockout" for r in self.tambah))
        self.assertEqual(Counter(r["keluarga"] for r in self.tambah).most_common(1)[0][1], 3)
        self.assertEqual(len({r["keluarga"] for r in self.tambah}), 20)
        c = Counter(r["intent_ae_usulan"] for r in self.tantang)
        self.assertEqual(c["urgent_stockout"], 24)
        self.assertEqual(sum(v for k, v in c.items() if k != "urgent_stockout"), 16)

    def test_tidak_ada_duplikat_dan_tidak_ada_kebocoran_ke_tantangan_beku(self):
        semua = [A.normalisasi(r["text"]) for r in self.tambah + self.tantang]
        self.assertEqual(len(semua), len(set(semua)))
        kt = {A.kerangka(r["text"]) for r in self.tambah}
        self.assertFalse(kt & {A.kerangka(r["text"]) for r in self.tantang})

    def test_tidak_menyalin_kalimat_dataset_ds(self):
        ada = set(self.ds["text"].map(A.normalisasi))
        self.assertFalse(ada & {A.normalisasi(r["text"]) for r in self.tambah + self.tantang})

    def test_pengecoh_tidak_berlabel_urgent(self):
        peng = [r for r in self.tantang if r["peran"] == "tantangan_beku_pengecoh"]
        self.assertEqual(len(peng), 16)
        self.assertTrue(all(r["intent_ae_usulan"] != "urgent_stockout" for r in peng))


if __name__ == "__main__":
    unittest.main()
