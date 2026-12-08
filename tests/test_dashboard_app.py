"""Uji asap aplikasi Streamlit (tanpa browser). Dilewati bila streamlit belum terpasang."""

import datetime as dt
import os
import tempfile
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:
    from streamlit.testing.v1 import AppTest
except ImportError:  # pragma: no cover
    AppTest = None


@unittest.skipIf(AppTest is None, "streamlit belum terpasang (requirements-dashboard.txt)")
class TestApp(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        lama = os.environ.get("SULTAF_LEDGER_DIR")
        os.environ["SULTAF_LEDGER_DIR"] = tmp.name
        self.addCleanup(lambda: os.environ.pop("SULTAF_LEDGER_DIR") if lama is None
                        else os.environ.__setitem__("SULTAF_LEDGER_DIR", lama))
        self.at = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=60).run()

    def metrik(self):
        return {m.label: m.value for m in self.at.metric}

    def test_angka_awal_dan_berubah_saat_difilter(self):
        self.assertFalse(self.at.exception)
        self.assertEqual(self.metrik()["Pengeluaran tercatat"], "Rp369.397.389")
        self.assertEqual(self.metrik()["Cakupan harga"], "90,8%")
        self.at.date_input[0].set_value((dt.date(2026, 11, 1), dt.date(2026, 11, 30))).run()
        self.assertFalse(self.at.exception)
        self.assertNotEqual(self.metrik()["Pengeluaran tercatat"], "Rp369.397.389")

    def test_tab_keputusan_ikut_filter_dan_bisa_pilih_bahan(self):
        self.assertEqual(self.metrik()["Pengeluaran kategori"], "Rp179.142.532")
        self.assertEqual(self.metrik()["Item berharga / terbeli"], "178 / 199")
        self.at.selectbox(key="kep-bahan").set_value("Cabai bubuk (B059)").run()
        self.assertEqual(self.metrik()["Tidak terpenuhi penuh"], "6 dari 22 item")
        self.at.selectbox(key="kep-supplier").set_value("Saffron (B017)").run()
        self.assertEqual(self.metrik()["Habis/terbatas, 8 minggu"], "4 dari 16")
        self.at.multiselect[0].set_value(["rempah"]).run()
        self.assertFalse(self.at.exception)
        self.assertNotEqual(self.metrik()["Pengeluaran kategori"], "Rp179.142.532")

    def test_label_simulasi_tampil(self):
        self.assertIn("SIMULASI", self.at.warning[0].value)

    def test_sumber_kosong(self):
        self.at.selectbox(key="sumber").set_value("Unggahan: data lapangan").run()
        self.assertFalse(self.at.exception)
        self.assertTrue(any("belum punya data" in i.value for i in self.at.info))

    def test_unggah_validasi_terapkan_lalu_kpi_berubah(self):
        class Berkas:
            def __init__(self, nama):
                self.name, self.isi = nama, (ROOT / "contracts" / "contoh" / "skenario_e2e" / nama).read_bytes()

            def getvalue(self):
                return self.isi

        def unggah(nama):
            with mock.patch("streamlit.file_uploader", return_value=Berkas(nama)):
                self.at.run()
                awal = self.metrik()
                tombol = [b for b in self.at.button if b.label == "Terapkan"]
                if tombol:
                    tombol[0].click().run()
                self.assertFalse(self.at.exception)
                return awal

        self.at.radio[0].set_value("Uji / simulasi")
        self.at.text_input[0].set_value("skenario e2e")
        pratinjau = unggah("01_batch_awal.csv")
        self.assertEqual((pratinjau["Baris sah"], pratinjau["Item baru"]), ("5", "5"))
        self.at.selectbox(key="sumber").set_value("Unggahan: uji/simulasi").run()
        self.assertEqual(self.metrik()["Pengeluaran tercatat"], "Rp350.000")
        self.assertEqual(unggah("02_batch_update.csv")["Diperbarui"], "1")
        self.assertEqual(self.metrik()["Pengeluaran tercatat"], "Rp460.000")
        unggah("01_batch_awal.csv")  # impor ulang: tidak ada tombol, angka tetap
        self.assertEqual(self.metrik()["Pengeluaran tercatat"], "Rp460.000")
        self.assertTrue(any("sudah pernah diimpor" in i.value for i in self.at.info))


if __name__ == "__main__":
    unittest.main()
