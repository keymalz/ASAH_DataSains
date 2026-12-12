"""Uji keluaran F24 (tanpa melatih ulang) dan contoh estimasi mingguan F27."""

import json
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import buat_estimasi_mingguan as E  # noqa: E402


class TestF24(unittest.TestCase):
    def test_hasil_tersimpan_sama_dengan_angka_audit(self):
        skor = pd.read_csv(ROOT / "reports" / "f24" / "f24_skor.csv")
        self.assertEqual(len(skor), 9)
        self.assertTrue((skor["selisih_dari_audit"].abs() < 1e-5).all())


class TestEstimasi(unittest.TestCase):
    def test_sama_dengan_hitung_langsung(self):
        t = E.hitung()
        d = pd.read_csv(E.DATA, parse_dates=["minggu"])
        d = d[d["minggu_lengkap"].astype(bool)]
        b001 = d[d["id_bahan"] == "B001"].sort_values("minggu").tail(4)
        baris = t.set_index("id_bahan").loc["B001"]
        self.assertAlmostEqual(baris["estimasi_kuantitas"], b001["target_kuantitas_diminta"].mean(), delta=0.05)
        self.assertEqual(pd.Timestamp(baris["minggu_target"]), b001["minggu"].max() + pd.Timedelta(weeks=1))
        self.assertEqual((baris["satuan"], baris["metode"]), ("g", "rata_rata_4_minggu"))

    def test_file_tersimpan_berlabel_dan_sesuai(self):
        j = json.loads((E.OUT / "estimasi_permintaan_mingguan.json").read_text("utf-8"))
        self.assertTrue(j["is_simulasi"])
        baru = json.loads(E.hitung().to_json(orient="records"))   # NaN -> null, sama seperti berkas
        self.assertEqual(j["data"], baru)


if __name__ == "__main__":
    unittest.main()
