"""Uji alur impor data client dengan contoh batch BUATAN (bukan data Sultaf)."""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from sultaf_ds import client_import as CI  # noqa: E402

PROC = ROOT / "data/processed"
BATCH_A = ROOT / "data/client_batches/CONTOH_UJI_penawaran_2026-12-07_a.csv"
BATCH_B = ROOT / "data/client_batches/CONTOH_UJI_penawaran_2026-12-07_b.csv"


@unittest.skipUnless((PROC / "katalog_bahan.csv").exists(), "jalankan run_pipeline.py dulu")
class TestClientImport(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ledger = self.tmp / "ledger.csv"
        self.review = self.tmp / "review.csv"
        self.kat = pd.read_csv(PROC / "katalog_bahan.csv")
        self.toko = pd.read_csv(PROC / "toko.csv")
        self.mapping = pd.read_csv(ROOT / "config/id_mapping.csv", comment="#")
        self.mapping = pd.concat([self.mapping, pd.DataFrame([dict(sistem_sumber="contoh_uji", entitas="toko",
                                                                    kunci_sumber="Toko Arab Langganan Pak Arif",
                                                                    id_internal="T14", catatan="contoh")])])

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def _imp(self, path):
        return CI.import_batch(path, self.ledger, self.review, self.kat, self.toko, self.mapping,
                               sumber_data="CONTOH_UJI_IMPOR", is_dummy=True, now="2026-12-07T09:00:00")

    def test_alur_batch(self):
        a = self._imp(BATCH_A)
        self.assertEqual(a["status"], "DIIMPOR")
        self.assertEqual(a["baris_baru"], 2)
        self.assertEqual(a["baris_review"], 1)  # nama bahan tidak dikenal -> review, tidak ditebak

        again = self._imp(BATCH_A)  # impor ulang file yang sama
        self.assertEqual(again["status"], "SUDAH_DIIMPOR")
        self.assertEqual(again["total_baris_ledger"], 2)

        b = self._imp(BATCH_B)  # harga kapulaga hijau di T14 tanggal 7 Des berubah
        self.assertEqual(b["versi_digantikan"], 1)
        ledger = pd.read_csv(self.ledger, dtype=str)
        self.assertEqual(len(ledger), 3)  # versi lama tetap disimpan
        active = CI.active_view(self.ledger)
        row = active[(active.id_bahan == "B006") & (active.id_toko == "T14")]
        self.assertEqual(len(row), 1)
        self.assertEqual(float(row.iloc[0]["harga_per_satuan"]), 27000.0)
        self.assertEqual(float(row.iloc[0]["harga_per_satuan_baku"]), 270.0)
        old = ledger[(ledger.id_bahan == "B006") & (ledger.aktif == "False")]
        self.assertEqual(float(old.iloc[0]["harga_per_satuan"]), 26000.0)
        self.assertTrue(old.iloc[0]["digantikan_oleh_batch"].startswith("CONTOH_UJI_penawaran_2026-12-07_b"))
        # data impor tidak bercampur dengan sintetis
        self.assertTrue((ledger["sumber_data"] == "CONTOH_UJI_IMPOR").all())


if __name__ == "__main__":
    unittest.main()
