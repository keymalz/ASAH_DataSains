"""Uji Keputusan Belanja: angka demo, filter sempit, data kosong, harga hilang, semua PENDING."""

import datetime as dt
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds import dashboard_data as D  # noqa: E402
from sultaf_ds import keputusan as K  # noqa: E402

REF = D.muat_referensi(ROOT)
SIM = D.muat_simulasi(ROOT)
AKHIR = dt.date(2026, 11, 30)


class TestSkenarioDemo(unittest.TestCase):
    def test_daging(self):
        top = K.konsentrasi_pengeluaran(SIM).iloc[0]
        self.assertEqual((top["kategori"], top["total_pengeluaran_tercatat_idr"], top["porsi_dari_total_tercatat_pct"],
                          top["item_terbeli_dengan_harga"], top["item_terbeli"]),
                         ("daging", 179142532, 48.5, 178, 199))
        r = K.rincian_kategori(SIM, "daging")
        self.assertEqual((len(r["baris"]), r["item_tanpa_harga"]), (199, 21))
        self.assertAlmostEqual(r["baris"]["total_biaya_aktual"].sum(), 179142532, delta=1)
        self.assertTrue(r["baris"]["harga_aktual_per_satuan"].head(21).isna().all())

    def test_cabai_bubuk(self):
        daftar = K.sering_tidak_terpenuhi(SIM)
        self.assertEqual(list(daftar["kejadian"]), sorted(daftar["kejadian"], reverse=True))
        c = daftar.set_index("id_bahan").loc["B059"]
        self.assertEqual((c["kejadian"], c["item_sebagian"], c["item_gagal"], c["item_selesai"],
                          c["pct_tidak_terpenuhi_penuh"]), (6, 3, 3, 22, 27.3))
        r = K.rincian_bahan(SIM, "B059")
        self.assertEqual((len(r["baris"]), r["alasan"]["kejadian"].sum()), (6, 6))

    def test_saffron(self):
        s = K.risiko_supplier(REF, AKHIR).set_index("id_bahan").loc["B017"]
        self.assertEqual((s["n_resep"], s["n_toko_tersedia_minggu_terakhir"], s["n_obs_tidak_tersedia"],
                          s["n_obs_status_diketahui"]), (4, 2, 4, 16))
        r = K.rincian_supplier(REF, "B017", AKHIR)
        self.assertEqual((len(r["baris"]), int(r["baris"]["ketersediaan"].isin(["habis", "terbatas"]).sum()),
                          len(r["toko_tersedia"]), r["tanggal_terakhir"]), (16, 4, 2, AKHIR))


class TestKasusTepi(unittest.TestCase):
    def test_filter_sempit_mengubah_angka_dan_baris(self):
        f = D.saring(SIM, dt.date(2026, 11, 1), AKHIR, bahan=["B059"])
        mentah = SIM[(SIM["id_bahan"] == "B059") & (SIM["waktu_permintaan"].dt.date >= dt.date(2026, 11, 1))]
        self.assertEqual(len(f), len(mentah))
        harap = int(mentah["status"].isin(["GAGAL", "TERBELI_SEBAGIAN"]).sum())
        self.assertEqual(len(K.rincian_bahan(f, "B059")["baris"]), harap)
        self.assertEqual(int(K.sering_tidak_terpenuhi(f)["kejadian"].sum()), harap)
        self.assertEqual(list(K.risiko_supplier(REF, AKHIR, bahan=["B017"])["id_bahan"]), ["B017"])

    def test_data_kosong(self):
        kosong = D.saring(SIM, dt.date(2030, 1, 1))
        self.assertTrue(K.konsentrasi_pengeluaran(kosong).empty)
        self.assertTrue(K.sering_tidak_terpenuhi(kosong).empty)
        self.assertTrue(K.risiko_supplier(REF, dt.date(2020, 1, 1)).empty)
        self.assertEqual(K.rincian_supplier(REF, "B017", dt.date(2020, 1, 1))["tindakan"], [])

    def test_semua_harga_hilang_bukan_nol(self):
        f = SIM[(SIM["kategori"] == "daging") & SIM["status"].eq("TERBELI_PENUH")].head(5)
        f = f.assign(harga_aktual_per_satuan=float("nan"), total_biaya_aktual=float("nan"))
        top = K.konsentrasi_pengeluaran(f).iloc[0]
        self.assertTrue(pd.isna(top["total_pengeluaran_tercatat_idr"]))
        self.assertEqual(K.rincian_kategori(f, "daging")["item_tanpa_harga"], 5)

    def test_semua_pending(self):
        f = SIM[SIM["status"] == "PENDING"]
        self.assertGreater(len(f), 0)
        self.assertTrue(K.konsentrasi_pengeluaran(f).empty)
        self.assertTrue(K.sering_tidak_terpenuhi(f).empty)


if __name__ == "__main__":
    unittest.main()
