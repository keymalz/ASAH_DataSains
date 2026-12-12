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
        os.environ["SULTAF_MODE"] = "lokal"   # perilaku lengkap; mode publik/manajemen diuji di TestMode
        self.addCleanup(lambda: os.environ.pop("SULTAF_MODE", None))
        self.addCleanup(lambda: os.environ.pop("SULTAF_LEDGER_DIR") if lama is None
                        else os.environ.__setitem__("SULTAF_LEDGER_DIR", lama))
        self.at = self.buka("ringkasan")

    def buka(self, halaman: str):
        """Buka app langsung di satu halaman (navigasi lewat url_path tidak tersedia di AppTest)."""
        lama = os.environ.get("SULTAF_HALAMAN_AWAL")
        os.environ["SULTAF_HALAMAN_AWAL"] = halaman
        try:
            return AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=90).run()
        finally:
            if lama is None:
                os.environ.pop("SULTAF_HALAMAN_AWAL")
            else:
                os.environ["SULTAF_HALAMAN_AWAL"] = lama

    def dengan_env(self, **env):
        lama = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        self.addCleanup(lambda: [os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
                                 for k, v in lama.items()])

    def test_halaman_backend_pesan_jelas_bila_backend_mati_atau_salah_konfigurasi(self):
        self.dengan_env(SULTAF_API_URL="http://127.0.0.1:9", SULTAF_API_KEY="kunci-uji", SULTAF_API_TIMEOUT="1")
        self.at = self.buka("backend")
        self.assertFalse(self.at.exception)
        self.assertTrue(any("tidak terjangkau" in e.value for e in self.at.error))
        self.assertFalse(any("kunci-uji" in e.value for e in self.at.error))   # rahasia tidak bocor ke layar
        self.dengan_env(SULTAF_API_KEY="")
        self.at = self.buka("backend")
        self.assertTrue(any("SULTAF_API_KEY" in e.value for e in self.at.error))

    def metrik(self):
        return {m.label: m.value for m in self.at.metric}

    def test_angka_awal_dan_berubah_saat_difilter(self):
        self.assertFalse(self.at.exception)
        self.assertEqual(self.metrik()["Pengeluaran tercatat"], "Rp369.397.389")
        self.assertEqual(self.metrik()["Cakupan harga"], "90,8%")
        self.at.date_input[0].set_value((dt.date(2026, 11, 1), dt.date(2026, 11, 30))).run()
        self.assertFalse(self.at.exception)
        self.assertNotEqual(self.metrik()["Pengeluaran tercatat"], "Rp369.397.389")

    def test_halaman_bahan_ikut_filter_dan_bisa_pilih_bahan(self):
        self.at = self.buka("bahan")
        self.assertFalse(self.at.exception)
        self.assertEqual(self.metrik()["Pengeluaran kategori"], "Rp179.142.532")
        self.assertEqual(self.metrik()["Item berharga / terbeli"], "178 / 199")
        self.at.selectbox(key="kep-bahan").set_value("Cabai bubuk (B059)").run()
        self.assertEqual(self.metrik()["Tidak terpenuhi penuh"], "6 dari 22 item")
        self.at.multiselect[0].set_value(["rempah"]).run()
        self.assertFalse(self.at.exception)
        self.assertNotEqual(self.metrik()["Pengeluaran kategori"], "Rp179.142.532")

    def test_halaman_supplier_pasokan_rawan(self):
        self.at = self.buka("supplier")
        self.assertFalse(self.at.exception)
        self.at.selectbox(key="kep-supplier").set_value("Saffron (B017)").run()
        self.assertEqual(self.metrik()["Habis/terbatas, 8 minggu"], "4 dari 16")

    def test_filter_global_berlaku_di_semua_halaman(self):
        """Satu filter status yang sama harus mengubah angka di halaman Ringkasan dan Supplier."""
        total = self.metrik()["Pengeluaran tercatat"]
        self.at.multiselect(key="sts-Histori simulasi (demo)").set_value(["GAGAL"]).run()
        self.assertFalse(self.at.exception)
        self.assertNotEqual(self.metrik()["Pengeluaran tercatat"], total)
        self.assertEqual(self.metrik()["Pengeluaran tercatat"], "Tidak diketahui")  # item GAGAL tidak berharga

    def test_semua_halaman_tanpa_galat_dan_berlabel(self):
        for h in ["ringkasan", "bahan", "supplier", "prakiraan", "mutu", "perbarui"]:
            at = self.buka(h)
            self.assertFalse(at.exception, h)
            self.assertTrue(any("SIMULASI" in w.value for w in at.warning), h)

    def test_halaman_prakiraan_menyatakan_tidak_ada_model_ml(self):
        at = self.buka("prakiraan")
        teks = " ".join(m.value for m in at.markdown) + " ".join(c.value for c in at.caption)
        self.assertIn("tidak ada model machine learning", teks.lower())
        self.assertTrue(any("tidak diberi estimasi" in i.value for i in at.info))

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

        up = self.buka("perbarui")

        def unggah(nama):
            with mock.patch("streamlit.file_uploader", return_value=Berkas(nama)):
                up.run()
                awal = {m.label: m.value for m in up.metric}
                tombol = [b for b in up.button if b.label == "Terapkan"]
                if tombol:
                    tombol[0].click().run()
                self.assertFalse(up.exception)
                return awal

        def ringkasan_unggahan():
            at = self.buka("ringkasan")
            at.selectbox(key="sumber").set_value("Unggahan: uji/simulasi").run()
            self.assertFalse(at.exception)
            return {m.label: m.value for m in at.metric}

        up.radio[0].set_value("Uji / simulasi")
        up.text_input[0].set_value("skenario e2e")
        pratinjau = unggah("01_batch_awal.csv")
        self.assertEqual((pratinjau["Baris sah"], pratinjau["Item baru"]), ("5", "5"))
        self.assertEqual(ringkasan_unggahan()["Pengeluaran tercatat"], "Rp350.000")
        self.assertEqual(unggah("02_batch_update.csv")["Diperbarui"], "1")
        self.assertEqual(ringkasan_unggahan()["Pengeluaran tercatat"], "Rp460.000")
        unggah("01_batch_awal.csv")  # impor ulang: tidak ada tombol, angka tetap
        self.assertEqual(ringkasan_unggahan()["Pengeluaran tercatat"], "Rp460.000")
        self.assertTrue(any("sudah pernah diimpor" in i.value for i in up.info))

    def test_pembaruan_data_selesai_dalam_5_detik(self):
        """FR-18: dari unggah sampai angka berubah <= 5 detik (impor + hitung ulang KPI)."""
        import time

        class Berkas:
            name = "01_batch_awal.csv"

            def getvalue(self):
                return (ROOT / "contracts" / "contoh" / "skenario_e2e" / "01_batch_awal.csv").read_bytes()

        up = self.buka("perbarui")
        up.radio[0].set_value("Uji / simulasi")
        up.text_input[0].set_value("uji waktu")
        with mock.patch("streamlit.file_uploader", return_value=Berkas()):
            up.run()
            tombol = [b for b in up.button if b.label == "Terapkan"][0]
            t0 = time.perf_counter()
            tombol.click().run()
            at = self.buka("ringkasan")
            at.selectbox(key="sumber").set_value("Unggahan: uji/simulasi").run()
            lama = time.perf_counter() - t0
        self.assertFalse(up.exception)
        self.assertLess(lama, 5.0, f"pembaruan memakan {lama:.2f} detik")




@unittest.skipIf(AppTest is None, "streamlit belum terpasang (requirements-dashboard.txt)")
class TestMode(unittest.TestCase):
    """Pemisahan mode publik (demo penilaian) dan manajemen (login)."""

    def setUp(self):
        for k in ("SULTAF_MODE", "SULTAF_API_URL", "SULTAF_API_KEY", "SULTAF_LEDGER_DIR", "SULTAF_HALAMAN_AWAL"):
            lama = os.environ.pop(k, None)
            if lama is not None:
                self.addCleanup(os.environ.__setitem__, k, lama)

    def env(self, **kv):
        os.environ.update(kv)
        self.addCleanup(lambda: [os.environ.pop(k, None) for k in kv])

    def buka(self, halaman="ringkasan", **session):
        self.env(SULTAF_HALAMAN_AWAL=halaman)
        at = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=90)
        for k, v in session.items():
            at.session_state[k] = v
        return at.run()

    def test_publik_adalah_bawaan_dan_tidak_membuka_backend(self):
        self.env(SULTAF_API_URL="http://127.0.0.1:9", SULTAF_API_KEY="kunci-rahasia-uji")
        at = self.buka()
        self.assertFalse(at.exception)
        self.assertTrue(any("Demo publik" in i.value for i in at.info))
        self.assertNotIn("Unggahan: data lapangan", at.sidebar.selectbox[0].options)
        self.assertEqual(at.title[0].value, "Dashboard belanja bahan - Sultaf (demo DS)")
        # halaman backend tidak terdaftar walau URL dan kunci ada di environment
        at2 = self.buka("backend")
        self.assertFalse(any("kunci-rahasia-uji" in str(e.value) for e in at2.error))
        self.assertFalse(any("Data backend" in str(h.value) for h in at2.subheader))

    def test_publik_unggahan_terisolasi_per_sesi(self):
        a = self.buka("perbarui")
        self.assertEqual(a.radio[0].options, ["Uji / simulasi"])   # tanpa "Data lapangan"

        def lokasi(dashboard_dir):
            import sys
            import streamlit as st
            sys.path.insert(0, dashboard_dir)
            import umum as U
            st.write(str(U.ledger()[True]))

        def jalankan():
            at = AppTest.from_function(lokasi, args=(str(ROOT / "dashboard"),), default_timeout=60).run()
            self.assertFalse(at.exception)
            return at.markdown[0].value

        p1, p2 = jalankan(), jalankan()
        self.assertNotEqual(p1, p2)                                  # dua sesi, dua folder
        self.assertIn("sultaf_sesi", p1)
        self.assertNotIn("client_batches", p1)                       # bukan ledger bersama di repo
        self.env(SULTAF_MODE="lokal")
        self.assertIn("client_batches", jalankan())                  # mode lokal: perilaku lama
        self.env(SULTAF_LEDGER_DIR="/tmp/dipaksa")
        self.assertIn("dipaksa", jalankan())                         # env eksplisit menang (dipakai tes dan Docker)

    def test_manajemen_tanpa_login_tidak_menampilkan_data(self):
        self.env(SULTAF_MODE="manajemen", SULTAF_API_URL="http://127.0.0.1:9")
        at = self.buka()
        self.assertFalse(at.exception)
        self.assertTrue(any("Akses terbatas" in i.value for i in at.info))
        self.assertEqual(len(at.metric), 0)           # tidak ada angka
        self.assertEqual(len(at.sidebar.selectbox), 0)  # tidak ada filter/data
        self.assertEqual(len(at.text_input), 2)         # hanya formulir login

    def test_manajemen_tanpa_url_tidak_menampilkan_apa_pun(self):
        self.env(SULTAF_MODE="manajemen")
        at = self.buka()
        self.assertTrue(any("belum dikonfigurasi" in e.value for e in at.error))
        self.assertEqual(len(at.metric), 0)

    def test_manajemen_setelah_masuk_menampilkan_dashboard(self):
        self.env(SULTAF_MODE="manajemen", SULTAF_API_URL="http://127.0.0.1:9")
        at = self.buka(_token="token-uji", _user={"nama": "Budi", "username": "budi", "role": "MANAJEMEN"})
        self.assertFalse(at.exception)
        self.assertGreater(len(at.metric), 0)
        self.assertTrue(any("Budi" in c.value for c in at.sidebar.caption))


if __name__ == "__main__":
    unittest.main()
