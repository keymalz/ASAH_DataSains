"""Uji mesin insight dan filter/analitik dashboard tambahan. Angka acuan dari data simulasi tetap (seed 20261204)."""

import datetime as dt
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds import dashboard_data as D  # noqa: E402
from sultaf_ds import insight as I  # noqa: E402
from sultaf_ds import kpi  # noqa: E402

REF = D.muat_referensi(ROOT)
SIM = D.muat_simulasi(ROOT)
BAGIAN = {"id", "pertanyaan", "bukti", "interpretasi", "rekomendasi", "batasan", "bukti_cukup", "label"}
TERLARANG = ["hemat", "penghematan", "kurangi waktu", "mengurangi waktu", "nol sold", "zero stock", "pasti", "dijamin"]


def semua():
    return I.semua(SIM, REF, dt.date(2026, 11, 30), None, None, "DATA SIMULASI / UJI")


class TestInsight(unittest.TestCase):
    def test_lima_bagian_dan_label(self):
        for x in semua():
            self.assertEqual(set(x), BAGIAN)
            self.assertTrue(x["batasan"], x["id"])
            self.assertIn("SIMULASI", x["label"])

    def test_angka_bukti_sama_dengan_kpi(self):
        r = kpi.ringkasan_pengeluaran(SIM)
        teks = " ".join(I.pengeluaran(SIM, "L")["bukti"])
        self.assertIn("Rp179.142.532", teks)
        self.assertIn("48,5%", teks)
        self.assertIn(f"{r['item_terbeli_dengan_harga']} dari {r['item_terbeli']}", teks)

    def test_tanpa_klaim_terlarang(self):
        for x in semua():
            blob = " ".join([x["interpretasi"], *x["bukti"], *x["rekomendasi"], *x["batasan"]]).lower()
            for kata in TERLARANG:
                self.assertNotIn(kata, blob, (x["id"], kata))

    def test_deterministik(self):
        self.assertEqual(semua(), semua())

    def test_urgensi_selisih_kecil_tidak_disimpulkan(self):
        x = I.urgensi(SIM, "L")
        self.assertIn("tidak cukup besar", x["interpretasi"])
        self.assertEqual(x["rekomendasi"], [])

    def test_sampel_kecil_tidak_diberi_rekomendasi(self):
        kecil = SIM[SIM["status"].isin(["GAGAL", "TERBELI_SEBAGIAN"])].head(5)
        x = I.pemenuhan(kecil, "L")
        self.assertFalse(x["bukti_cukup"])
        self.assertEqual(x["rekomendasi"], [])
        self.assertEqual(I.urgensi(SIM.head(10), "L")["bukti_cukup"], False)

    def test_data_kosong(self):
        kosong = SIM.iloc[0:0]
        for fn in (I.pengeluaran, I.pemenuhan, I.urgensi):
            x = fn(kosong, "L")
            self.assertFalse(x["bukti_cukup"])
            self.assertEqual(x["rekomendasi"], [])

    def test_item_tanpa_harga_disebut_batas_bawah(self):
        x = I.pengeluaran(SIM, "L")
        self.assertTrue(any("batas bawah" in b for b in x["batasan"]))
        self.assertTrue(any("Lengkapi harga" in r for r in x["rekomendasi"]))


class TestFilterBaru(unittest.TestCase):
    def test_status_dan_urgensi(self):
        g = D.saring(SIM, status=["GAGAL"])
        self.assertEqual(set(g["status"]), {"GAGAL"})
        self.assertEqual(len(g), 207)
        gu = D.saring(SIM, status=["GAGAL"], urgensi=["urgent"])
        self.assertTrue((gu["urgensi"] == "urgent").all())
        self.assertLess(len(gu), len(g))

    def test_supplier_menyingkirkan_item_tanpa_toko(self):
        t4 = D.saring(SIM, toko=["T04"])
        self.assertTrue((t4["id_toko_aktual"] == "T04").all())
        self.assertFalse(t4["status"].isin(["GAGAL", "PENDING"]).any())

    def test_tanpa_toko_memunculkan_gagal_dan_pending(self):
        t = D.saring(SIM, toko=[D.TANPA_TOKO])
        self.assertEqual(t["status"].value_counts().to_dict(), {"GAGAL": 207, "PENDING": 18})

    def test_filter_digabung_adalah_irisan(self):
        a = D.saring(SIM, kategori=["daging"], status=["TERBELI_PENUH"], urgensi=["urgent"])
        self.assertTrue((a["kategori"] == "daging").all() and (a["status"] == "TERBELI_PENUH").all())

    def test_tanggal_inklusif_dan_total_cocok_antar_pemecahan(self):
        total = kpi.ringkasan_pengeluaran(SIM)["total_pengeluaran_tercatat_idr"]
        paro = sum(kpi.ringkasan_pengeluaran(D.saring(SIM, mulai, selesai))["total_pengeluaran_tercatat_idr"] or 0
                   for mulai, selesai in [(None, dt.date(2026, 5, 31)), (dt.date(2026, 6, 1), None)])
        self.assertAlmostEqual(total, paro, places=2)


class TestAnalitik(unittest.TestCase):
    def test_total_per_bahan_dan_per_supplier_sama_dengan_total(self):
        total = kpi.ringkasan_pengeluaran(SIM)["total_pengeluaran_tercatat_idr"]
        self.assertAlmostEqual(D.analitik_bahan(SIM)["total_pengeluaran_tercatat_idr"].sum(), total, places=2)
        self.assertAlmostEqual(D.analitik_supplier(SIM, REF["toko"])["total_pengeluaran_tercatat_idr"].sum(), total, places=2)

    def test_bahan_tanpa_harga_kosong_bukan_nol(self):
        d = SIM[SIM["id_bahan"] == "B001"].assign(harga_aktual_per_satuan=None, total_biaya_aktual=None)
        d = d[d["status"].isin(["TERBELI_PENUH", "TERBELI_SEBAGIAN"])]
        t = D.analitik_bahan(d)
        self.assertTrue(pd.isna(t.loc[0, "total_pengeluaran_tercatat_idr"]))

    def test_tren_harga_median_per_bulan(self):
        t = D.tren_harga(SIM, "B001")
        self.assertGreater(len(t), 6)
        self.assertTrue((t["harga_median_per_satuan"] > 0).all())
        self.assertTrue(D.tren_harga(SIM.iloc[0:0], "B001").empty)

    def test_analitik_kosong(self):
        self.assertTrue(D.analitik_bahan(SIM.iloc[0:0]).empty)
        self.assertTrue(D.analitik_supplier(SIM.iloc[0:0], REF["toko"]).empty)



class TestPrakiraan(unittest.TestCase):
    def test_nama_metode_mudah_dibaca_dan_tanpa_klaim_ml(self):
        import json
        pil = json.loads((ROOT / "reports" / "forecast" / "pemilihan_metode.json").read_text("utf-8"))
        tabel = pd.DataFrame({"status": ["OK", "TIDAK_ADA_RIWAYAT"]})
        x = I.prakiraan(tabel, pil, "DATA SIMULASI")
        blob = " ".join([x["interpretasi"], *x["bukti"]])
        self.assertNotIn("rata2_4_minggu", blob)
        self.assertIn("Baseline: rata-rata 4 minggu", blob)
        self.assertIn("tidak ada model machine learning", x["interpretasi"])


if __name__ == "__main__":
    unittest.main()
