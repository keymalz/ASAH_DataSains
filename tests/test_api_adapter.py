"""Uji adapter API Full-stack dengan fixture sintetis berbentuk respons asli."""

import json
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds import api_adapter as A  # noqa: E402
from sultaf_ds import kpi  # noqa: E402

FX = ROOT / "tests" / "fixtures" / "api"
KATALOG = pd.read_csv(ROOT / "data" / "processed" / "katalog_bahan.csv")
LABEL = "DATA SIMULASI - fixture tes"


def muat(nama):
    return json.loads((FX / f"{nama}.json").read_text("utf-8"))["data"]


class TestAdapter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.peta = A.peta_bahan(muat("barang"), KATALOG)
        cls.beli, cls.tolak = A.pembelian_dari_barang_masuk(muat("barang_masuk"), cls.peta, LABEL)

    def test_konversi_satuan_sah(self):
        b = self.beli.set_index("id_baris")
        self.assertEqual((b.loc["M101-1", "kuantitas_baku"], b.loc["M101-1", "satuan_baku"]), (5000.0, "g"))
        self.assertAlmostEqual(b.loc["M101-1", "harga_per_satuan_baku"], 53.0)
        self.assertAlmostEqual(b.loc["M101-1", "total_biaya_idr"], 265000.0)
        self.assertEqual((b.loc["M102-1", "kuantitas_baku"], b.loc["M102-1", "satuan_baku"]), (2000.0, "ml"))
        self.assertAlmostEqual(b.loc["M102-1", "total_biaya_idr"], 80000.0)

    def test_harga_nol_dari_api_dianggap_tidak_diketahui(self):
        b = self.beli.set_index("id_baris").loc["M101-2"]
        self.assertTrue(pd.isna(b["harga_per_satuan_baku"]) and pd.isna(b["total_biaya_idr"]))

    def test_konversi_tebakan_ditolak(self):
        alasan = self.tolak.set_index("id_baris")["alasan"]
        self.assertIn("massa<->butir", alasan["M102-2"])     # telur kg -> butir
        self.assertIn("tidak punya konversi baku", alasan["M102-3"])  # roti pita pak
        self.assertIn("tidak ada di katalog", alasan["M102-4"])
        self.assertIn("jumlah harus > 0", alasan["M102-5"])
        self.assertEqual(len(self.beli) + len(self.tolak), 7)

    def test_label_data_wajib(self):
        with self.assertRaises(ValueError):
            A.pembelian_dari_barang_masuk(muat("barang_masuk"), self.peta, " ")
        self.assertTrue((self.beli["label_data"] == LABEL).all())

    def test_ringkasan_sama_dengan_kpi_untuk_data_ekuivalen(self):
        """Angka pengeluaran adapter harus sama dengan kpi.ringkasan_pengeluaran pada ledger ekuivalen."""
        r = A.ringkasan_pembelian(self.beli)
        ledger = pd.DataFrame({
            "request_item_id": self.beli["id_baris"], "status": "TERBELI_PENUH", "id_bahan": self.beli["id_bahan"],
            "satuan_baku": self.beli["satuan_baku"], "kuantitas_diminta": self.beli["kuantitas_baku"],
            "kuantitas_dibeli": self.beli["kuantitas_baku"], "harga_aktual_per_satuan": self.beli["harga_per_satuan_baku"],
            "total_biaya_aktual": self.beli["total_biaya_idr"]})
        k = kpi.ringkasan_pengeluaran(ledger)
        for kunci in ["total_pengeluaran_tercatat_idr", "item_terbeli", "item_terbeli_dengan_harga", "cakupan_harga_pct"]:
            self.assertEqual(r[kunci], k[kunci], kunci)
        self.assertEqual(r["total_pengeluaran_tercatat_idr"], 345000.0)

    def test_permintaan_tanpa_status_pemenuhan(self):
        d = A.permintaan_dari_pesanan(muat("pesanan"), self.peta)
        self.assertNotIn("status", d.columns)
        self.assertEqual(len(d), 3)
        self.assertFalse(d.set_index("request_item_id").loc["P8-B5", "dapat_dipetakan"])  # roti pita pak
        self.assertEqual(d.set_index("request_item_id").loc["P7-B1", "kuantitas_diminta_baku"], 5000.0)

    def test_gap_skema_terdokumentasi(self):
        butuh = {g["kebutuhan_ds"] for g in A.GAP_SKEMA}
        self.assertTrue(any("Urgensi" in b for b in butuh))
        self.assertTrue(any("Tautan pembelian" in b for b in butuh))
        self.assertTrue(all(not g["ada_di_api"] for g in A.GAP_SKEMA))

    def test_tanpa_data(self):
        b, t = A.pembelian_dari_barang_masuk([], self.peta, LABEL)
        self.assertTrue(b.empty and t.empty)
        self.assertIsNone(A.ringkasan_pembelian(b)["total_pengeluaran_tercatat_idr"])


if __name__ == "__main__":
    unittest.main()
