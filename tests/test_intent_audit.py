"""Uji audit data intent: deteksi duplikat/bertentangan, pemisahan per kelompok tanpa kebocoran, set uji >= 100."""

import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from sultaf_ds import intent_audit as A  # noqa: E402


class TestAuditKecil(unittest.TestCase):
    def test_duplikat_dan_bertentangan(self):
        d = pd.DataFrame({"text": ["Cek harga cabai 5 kg", "cek harga cabai 5 kg!", "cari toko beras", "cari toko beras"],
                          "label": ["cek_harga", "cek_harga", "cari_toko", "cek_harga"]})
        r = A.audit(d)
        self.assertEqual(r["duplikat_persis"], 2)
        self.assertEqual(r["teks_dengan_label_bertentangan"], 1)

    def test_kerangka_mengabaikan_angka(self):
        self.assertEqual(A.kerangka("Buat daftar 15 porsi"), A.kerangka("buat daftar 20 porsi"))


class TestDataAsli(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = pd.read_csv(ROOT / "data" / "processed" / "intent_berlabel.csv")
        cls.pisah = A.pisah_per_kelompok(cls.df, 0.2, 20261204)

    def test_min_intent_dan_tanpa_label_bertentangan(self):
        r = A.audit(self.df)
        self.assertTrue(r["memenuhi_min_intent"])
        self.assertEqual(r["teks_dengan_label_bertentangan"], 0)
        self.assertEqual(r["kerangka_dengan_banyak_label"], 0)

    def test_pisah_per_kelompok_tanpa_kebocoran_dan_cukup_besar(self):
        k = A.kebocoran_antar_bagian(self.pisah)
        self.assertEqual(k["uji_dengan_kerangka_sama_di_latih"], 0)
        self.assertGreaterEqual(k["n_uji"], A.MIN_CONTOH_EVAL)
        self.assertEqual(len(self.pisah), len(self.df))

    def test_setiap_kelas_ada_di_uji_dan_latih(self):
        for bagian in ("latih", "uji"):
            self.assertEqual(set(self.pisah[self.pisah["bagian"] == bagian]["label"]), set(self.df["label"]))

    def test_deterministik(self):
        lagi = A.pisah_per_kelompok(self.df, 0.2, 20261204)
        pd.testing.assert_series_equal(self.pisah["bagian"], lagi["bagian"])


if __name__ == "__main__":
    unittest.main()
