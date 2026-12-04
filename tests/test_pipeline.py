"""Tes ujung-ke-ujung pada workbook mentah. Butuh data/raw/dataset_sintetis_sultaf_jogja_MENTAH.xlsx."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from sultaf_ds import cleaning, kpi, simulate  # noqa: E402

RAW = ROOT / "data/raw/dataset_sintetis_sultaf_jogja_MENTAH.xlsx"
RAW_SHA256 = "d4b564a006eddb3d2e445fdfb1f17ba64946d24def7373cf014b5493136df88b"


@unittest.skipUnless(RAW.exists(), "workbook mentah tidak ada")
class TestCleaning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = cleaning.file_sha256(RAW)
        cls.res = cleaning.run(RAW, ROOT / "config")
        cls.t = cls.res.tables

    def test_workbook_mentah_tidak_berubah(self):
        self.assertEqual(self.before, RAW_SHA256)
        self.assertEqual(cleaning.file_sha256(RAW), RAW_SHA256)

    def test_jumlah_baris(self):
        self.assertEqual(self.res.qa["input"]["baris_mentah_per_sheet"]["Supplier dan Penawaran"], 23339)
        self.assertEqual(len(self.t["katalog_bahan"]), 61)
        self.assertEqual(len(self.t["resep_standar"]), 20)
        self.assertEqual(len(self.t["komposisi_resep"]), 211)
        self.assertEqual(len(self.t["riwayat_penawaran"]), 23339 - 231)
        self.assertEqual(len(self.t["toko"]), 16)

    def test_riwayat_harga_tidak_hilang_saat_dedupe(self):
        r = self.t["riwayat_penawaran"]
        # T01/B001 punya 53 minggu penawaran; pengulangan id toko+bahan bukan duplikat
        self.assertEqual(len(r[(r.id_toko == "T01") & (r.id_bahan == "B001")]), 53)
        self.assertEqual(r.duplicated(["id_toko", "id_bahan", "tanggal_harga"]).sum(), 0)

    def test_harga_kosong_tidak_diisi_nol(self):
        r = self.t["riwayat_penawaran"]
        self.assertFalse((r["harga_per_satuan"] == 0).any())
        self.assertGreater(r["harga_per_satuan"].isna().sum(), 0)

    def test_konflik_satuan_resep_dikonversi(self):
        k = self.t["komposisi_resep"].set_index(["recipe_id", "id_bahan"])
        # sumber: jumlah '0.4 kg' dengan kolom satuan 'g' -> 400 g
        self.assertEqual(k.loc[("R004", "B025"), "jumlah_sumber"], "0.4 kg")
        self.assertEqual(k.loc[("R004", "B025"), "jumlah_untuk_porsi_dasar"], 400)
        self.assertIn("satuan_di_jumlah_beda_kolom", k.loc[("R004", "B025"), "flag_cleaning"])

    def test_konversi_tidak_sah_tidak_ditebak(self):
        r = self.t["riwayat_penawaran"]
        telur = r[r.id_bahan == "B047"]
        self.assertTrue(telur["harga_per_satuan_baku"].isna().all())
        self.assertTrue(telur["harga_per_satuan"].notna().any())
        self.assertTrue((self.res.review.kode_isu == "konversi_tidak_sah").any())

    def test_relasi_tidak_putus(self):
        kat = set(self.t["katalog_bahan"].id_bahan)
        self.assertTrue(self.t["komposisi_resep"].id_bahan.isin(kat).all())
        self.assertTrue(self.t["riwayat_penawaran"].id_bahan.isin(kat).all())
        self.assertTrue(self.t["riwayat_penawaran"].id_toko.isin(set(self.t["toko"].id_toko)).all())

    def test_simulasi_deterministik_dan_lengkap(self):
        args = (self.t["katalog_bahan"], self.t["resep_standar"], self.t["komposisi_resep"], self.t["riwayat_penawaran"])
        a, b = simulate.simulate(*args), simulate.simulate(*args)
        pd.testing.assert_frame_equal(a, b)
        self.assertTrue(a["is_simulasi"].all())
        self.assertTrue({"TERBELI_PENUH", "TERBELI_SEBAGIAN", "GAGAL", "PENDING"} <= set(a["status"]))
        bought = a[a["status"].isin(kpi.TERBELI)]
        self.assertTrue(bought["harga_aktual_per_satuan"].isna().any(), "harus ada kasus harga belum dicatat")
        part = a[a["status"] == "TERBELI_SEBAGIAN"]
        self.assertTrue((part["kuantitas_dibeli"] < part["kuantitas_diminta"]).all())
        self.assertTrue((part["kuantitas_dibeli"] > 0).all())
        self.assertTrue(a.loc[a["status"] == "PENDING", "kuantitas_dibeli"].isna().all())


class TestKpiManual(unittest.TestCase):
    """Satu transaksi uji yang bisa dihitung tangan (lihat README bagian 'Uji KPI manual')."""

    def test_angka_sama_dengan_hitung_tangan(self):
        items = pd.read_csv(ROOT / "tests/fixtures/transaksi_uji_manual.csv")
        r = kpi.ringkasan_pengeluaran(items)
        self.assertEqual(r["total_pengeluaran_tercatat_idr"], 5000 * 55 + 300 * 250)  # 350.000
        self.assertEqual(r["item_terbeli"], 3)
        self.assertEqual(r["item_terbeli_dengan_harga"], 2)
        self.assertEqual(r["cakupan_harga_pct"], 66.7)
        self.assertEqual(r["pct_terpenuhi_penuh"], 50.0)
        self.assertEqual(r["pct_gagal"], 25.0)

    def test_kelompok_tanpa_harga_bukan_nol(self):
        items = pd.read_csv(ROOT / "tests/fixtures/transaksi_uji_manual.csv")
        per = kpi.pengeluaran_per(items, "kategori").set_index("kategori")
        self.assertTrue(pd.isna(per.loc["unggas", "total_pengeluaran_tercatat_idr"]))
        self.assertEqual(per.loc["rempah_impor", "total_pengeluaran_tercatat_idr"], 75000)


if __name__ == "__main__":
    unittest.main()
