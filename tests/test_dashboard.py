"""Uji filter KPI dashboard dan impor item belanja. Angka acuan dihitung tangan."""

import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds import dashboard_data as D  # noqa: E402
from sultaf_ds import dictionary  # noqa: E402
from sultaf_ds import item_import as I  # noqa: E402

E2E = ROOT / "contracts" / "contoh" / "skenario_e2e"
REF = D.muat_referensi(ROOT)
KUNCI = ["total_pengeluaran_tercatat_idr", "item_total", "item_terbeli", "item_terbeli_dengan_harga",
         "cakupan_harga_pct", "pct_terpenuhi_penuh", "pct_gagal"]


def angka(items):
    r = D.hitung(items)["ringkasan"]
    return [r[k] for k in KUNCI]


class TestFilterKpi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = pd.read_csv(ROOT / "tests" / "fixtures" / "transaksi_uji_manual.csv")
        raw["waktu_permintaan"] = raw.get("waktu_permintaan", "2026-12-01 07:00")
        raw["kategori"] = raw["id_bahan"].map(REF["katalog"].set_index("id_bahan")["kategori"])
        raw["nama_bahan"] = raw["id_bahan"].map(REF["katalog"].set_index("id_bahan")["nama_bahan"])
        cls.uji = D.siapkan(raw)

    def test_tanpa_filter_sama_dengan_contoh_manual(self):
        self.assertEqual(angka(D.saring(self.uji)), [350000, 4, 3, 2, 66.7, 50.0, 25.0])
        acuan = json.loads((ROOT / "outputs" / "integration" / "contoh_kpi_uji_manual.json").read_text("utf-8"))
        self.assertIn("350000", json.dumps(acuan))

    def test_filter_bahan_item_sebagian(self):
        # B006: 300 g dari 500 g x Rp250 = Rp75.000 (kuantitas DIBELI, bukan diminta)
        self.assertEqual(angka(D.saring(self.uji, bahan=["B006"])), [75000, 1, 1, 1, 100.0, 0.0, 0.0])

    def test_item_tanpa_harga_tetap_masuk_cakupan(self):
        r = D.hitung(D.saring(self.uji, bahan=["B001", "B047"]))["ringkasan"]
        self.assertEqual((r["total_pengeluaran_tercatat_idr"], r["item_terbeli"], r["cakupan_harga_pct"]),
                         (275000, 2, 50.0))

    def test_filter_kategori_dan_tanggal_inklusif(self):
        hari = dt.date(2026, 12, 1)
        self.assertEqual(len(D.saring(self.uji, mulai=hari, selesai=hari)), 4)
        self.assertEqual(angka(D.saring(self.uji, kategori=["unggas"]))[:2], [None, 1])  # tanpa harga = tidak diketahui, bukan Rp0

    def test_hasil_kosong(self):
        kosong = D.saring(self.uji, mulai=dt.date(2027, 1, 1))
        self.assertEqual(D.hitung(kosong), {"kosong": True})
        self.assertTrue(D.prioritas(kosong, REF).empty)

    def test_semua_pending_tidak_error(self):
        p = self.uji.head(1).assign(status="PENDING", kuantitas_dibeli=float("nan"),
                                    harga_aktual_per_satuan=float("nan"), total_biaya_aktual=float("nan"))
        self.assertEqual(D.hitung(p)["ringkasan"]["item_pending"], 1)
        D.prioritas(p, REF, dt.date(2026, 11, 30))


class TestSimulasi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = D.muat_simulasi(ROOT)

    def test_tanpa_filter_sama_dengan_output_pipeline(self):
        self.assertEqual(angka(self.items), [369397389, 4405, 4180, 3795, 90.8, 87.8, 4.7])
        resmi = pd.read_csv(ROOT / "outputs" / "integration" / "bahan_prioritas.csv")
        p = D.prioritas(self.items, REF, dt.date(2026, 11, 30))
        self.assertEqual(list(p["id_bahan"]), list(resmi["id_bahan"]))

    def test_filter_bulan_sama_dengan_hitung_langsung(self):
        f = D.saring(self.items, mulai=dt.date(2026, 11, 1), selesai=dt.date(2026, 11, 30))
        raw = pd.read_csv(ROOT / "data" / "simulation" / "histori_belanja_simulasi.csv")
        nov = raw[raw["waktu_permintaan"].str.startswith("2026-11")]
        self.assertEqual(len(f), len(nov))
        self.assertAlmostEqual(D.hitung(f)["ringkasan"]["total_pengeluaran_tercatat_idr"],
                               nov["total_biaya_aktual"].sum(), places=2)
        self.assertAlmostEqual(D.hitung(f)["per_kategori"]["total_pengeluaran_tercatat_idr"].sum(),
                               nov["total_biaya_aktual"].sum(), delta=5)


class TestKamusLedger(unittest.TestCase):
    def test_semua_kolom_ledger_tercakup(self):
        kolom = I.ISI + I.META
        self.assertEqual([c for c in dictionary.SPEC["ledger_item_belanja"] if c != "_grain"], kolom)
        kamus = pd.read_csv(ROOT / "reports" / "data_dictionary.csv")
        self.assertEqual(list(kamus.loc[kamus["tabel"] == "ledger_item_belanja", "kolom"]), kolom)
        self.assertIn("ledger_item_belanja", (ROOT / "reports" / "data_dictionary.md").read_text("utf-8"))


class TestImporItem(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ledger = Path(self.tmp.name) / "ledger.csv"

    def impor(self, nama, **kw):
        arg = dict(sumber_data="skenario_e2e", is_simulasi=True) | kw
        return I.impor((E2E / nama).read_bytes(), nama, self.ledger, REF["katalog"], REF["toko"], **arg)

    def kpi(self):
        return angka(D.siapkan(I.item_aktif(self.ledger, REF["katalog"])))

    def test_pratinjau_tidak_menulis(self):
        h = self.impor("01_batch_awal.csv", terapkan=False)
        self.assertEqual((h["status"], h["item_baru"]), ("PRATINJAU", 5))
        self.assertFalse(self.ledger.exists())

    def test_update_mengubah_kpi_dan_impor_ulang_tidak_menggandakan(self):
        self.impor("01_batch_awal.csv")
        # 275.000 + 75.000; terbeli 3 (2 berharga); penuh 2/4 selesai; gagal 1/4
        self.assertEqual(self.kpi(), [350000, 5, 3, 2, 66.7, 50.0, 25.0])
        h = self.impor("02_batch_update.csv")
        self.assertEqual((h["item_baru"], h["item_diperbarui"]), (0, 1))
        # + 2.000 g x 55 = 110.000; PENDING jadi penuh: penuh 3/5, gagal 1/5, berharga 3/4
        sesudah = [460000, 5, 4, 3, 75.0, 60.0, 20.0]
        self.assertEqual(self.kpi(), sesudah)
        for nama in ["01_batch_awal.csv", "02_batch_update.csv"]:
            self.assertEqual(self.impor(nama)["status"], "SUDAH_DIIMPOR")
        self.assertEqual(self.kpi(), sesudah)
        led = pd.read_csv(self.ledger)
        self.assertEqual((len(led), int(led["aktif"].sum())), (6, 5))  # versi lama disimpan

    def test_isi_sama_nama_file_beda_tidak_menambah(self):
        self.impor("01_batch_awal.csv")
        data = (E2E / "01_batch_awal.csv").read_bytes() + b"\n"
        h = I.impor(data, "salinan.csv", self.ledger, REF["katalog"], REF["toko"], "skenario_e2e", True)
        self.assertEqual((h["status"], h["item_tidak_berubah"]), ("TIDAK_ADA_PERUBAHAN", 5))

    def test_baris_salah_punya_alasan(self):
        h = self.impor("03_batch_bermasalah.csv")
        self.assertEqual((h["baris_sah"], h["baris_ditolak"]), (1, 5))
        for baris, potongan in zip(h["ditolak"]["alasan"],
                                   ["katalog", "butir", "bukan 0", "format", "bukan angka"]):
            self.assertIn(potongan, baris)

    def test_bentuk_kontrak_full_stack_diterima(self):
        data = json.loads((ROOT / "contracts" / "contoh" / "input_item_belanja.json").read_text("utf-8"))["data"]
        isi = pd.DataFrame(data).to_csv(index=False).encode()
        h = I.impor(isi, "kontrak.csv", self.ledger, REF["katalog"], REF["toko"], "contoh kontrak", True)
        self.assertEqual((h["baris_sah"], h["baris_ditolak"]), (len(data), 0), h["ditolak"].to_string())
        r = D.hitung(D.siapkan(I.item_aktif(self.ledger, REF["katalog"])))["ringkasan"]
        self.assertAlmostEqual(r["total_pengeluaran_tercatat_idr"],
                               sum(d["total_biaya_aktual"] or 0 for d in data), delta=1)

    def test_file_salah_dan_label_campur_ditolak(self):
        with self.assertRaises(ValueError):
            I.impor(b"a,b\n1,2\n", "x.csv", self.ledger, REF["katalog"], REF["toko"], "uji", True)
        self.impor("01_batch_awal.csv")
        with self.assertRaises(ValueError):
            self.impor("02_batch_update.csv", is_simulasi=False)


if __name__ == "__main__":
    unittest.main()
