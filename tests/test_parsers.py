import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sultaf_ds import parsers as P  # noqa: E402


class TestHarga(unittest.TestCase):
    def test_format_harga_kotor(self):
        cases = {"Rp 55.000": 55000, "Rp55,000": 55000, "55rb": 55000, "52,5rb": 52500, "55000.00": 55000,
                 "55000": 55000, 55000: 55000, "Rp 1.250.000": 1250000, "Rp999": 999, "12.5": 12.5}
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(P.parse_price(raw), expected)

    def test_format_harga_tepi_phase2(self):
        cases = {"55.000,00": 55000, "Rp 55.000/kg": 55000, "  Rp. 55.000 ": 55000, "55 ribu": 55000,
                 "55,000.50": 55000.5}
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(P.parse_price(raw), expected)
        # ambigu / negatif / nol -> None, bukan angka tebakan
        for raw in ["55.000.00", "-5000", "Rp -5.000", "0,00", "1,5jt"]:
            with self.subTest(raw=raw):
                self.assertIsNone(P.parse_price(raw))

    def test_kosong_dan_nol_tidak_jadi_angka(self):
        for raw in ["", "-", "N/a", None, float("nan"), "0", 0, "abc"]:
            with self.subTest(raw=raw):
                self.assertIsNone(P.parse_price(raw))


class TestSatuan(unittest.TestCase):
    def test_variasi_satuan(self):
        for raw, code in {"g": "g", "gr": "g", "Gram": "g", "G": "g", "kg": "kg", "KG": "kg", "/kg": "kg",
                          "kilo": "kg", "ons": "ons", "1 ons": "ons", "100g": "100g", "100 gr": "100g",
                          "mili": "ml", "mL": "ml", "liter": "l", "L": "l", "ltr": "l", "Lembar": "lembar"}.items():
            with self.subTest(raw=raw):
                self.assertEqual(P.canonical_unit(raw), code)

    def test_konversi_sah(self):
        self.assertEqual(P.conversion_factor("kg", "g"), 1000)
        self.assertEqual(P.conversion_factor("ons", "g"), 100)
        self.assertEqual(P.conversion_factor("100g", "g"), 100)
        self.assertEqual(P.conversion_factor("l", "ml"), 1000)

    def test_konversi_lintas_dimensi_ditolak(self):
        self.assertIsNone(P.conversion_factor("ml", "g"))      # butuh massa jenis
        self.assertIsNone(P.conversion_factor("kg", "butir"))  # butuh berat per butir
        self.assertIsNone(P.conversion_factor("pak", "lembar"))
        self.assertIsNone(P.conversion_factor("pcs", "lembar"))

    def test_jumlah_dengan_satuan_menempel(self):
        self.assertEqual(P.parse_quantity("0.5 kg"), (0.5, "kg"))
        self.assertEqual(P.parse_quantity("80 ml"), (80.0, "ml"))
        self.assertEqual(P.parse_quantity("40"), (40.0, None))
        self.assertEqual(P.parse_quantity(1500), (1500.0, None))
        self.assertEqual(P.parse_quantity("-"), (None, None))

    def test_porsi(self):
        self.assertEqual(P.parse_count("10 porsi"), 10)
        self.assertEqual(P.parse_count("10 pax"), 10)
        self.assertEqual(P.parse_count(20), 20)
        self.assertIsNone(P.parse_count("sepuluh"))


class TestTanggal(unittest.TestCase):
    def test_format_campuran(self):
        target = dt.date(2026, 1, 12)
        for raw in ["2026-01-12", "2026/01/12", "12/01/2026", "12-01-2026", "12 Jan 2026", 46034, "46034",
                    dt.datetime(2026, 1, 12)]:
            with self.subTest(raw=raw):
                self.assertEqual(P.parse_date(raw).value, target)

    def test_nama_bulan_indonesia(self):
        self.assertEqual(P.parse_date("5 Des 2025").value, dt.date(2025, 12, 5))
        self.assertEqual(P.parse_date("5 Mei 2026").value, dt.date(2026, 5, 5))

    def test_bacaan_alternatif_bulan_dulu(self):
        self.assertEqual(P.alternative_month_first("05/06/2026"), dt.date(2026, 5, 6))
        self.assertEqual(P.alternative_month_first("01/02/2026"), dt.date(2026, 1, 2))
        self.assertIsNone(P.alternative_month_first("12/12/2026"))  # dua bacaan sama
        self.assertIsNone(P.alternative_month_first("13/01/2026"))  # tidak ambigu
        self.assertIsNone(P.alternative_month_first("2026-01-05"))  # format ISO tidak ambigu

    def test_tidak_valid(self):
        self.assertIsNone(P.parse_date("31/02/2026").value)
        self.assertIsNone(P.parse_date("kemarin").value)
        self.assertIsNone(P.parse_date(123).value)  # serial di luar 2000-2100


class TestTeks(unittest.TestCase):
    def test_karakter_nyasar_dan_huruf(self):
        self.assertEqual(P.normalize_case(P.clean_text("...Kapulaga hijau"), "sentence"), "Kapulaga hijau")
        self.assertEqual(P.normalize_case(P.clean_text("  TELUR AYAM "), "sentence"), "Telur ayam")
        self.assertEqual(P.normalize_case(P.clean_text("KOFTA DAGING"), "title"), "Kofta Daging")
        self.assertEqual(P.normalize_case(P.clean_text("Fattoush_"), "title"), "Fattoush")
        self.assertEqual(P.normalize_case("Za'atar", "sentence"), "Za'atar")

    def test_alias(self):
        self.assertEqual(P.normalize_aliases("cengkih / clove / cengke"), "cengkih|clove|cengke")
        self.assertEqual(P.normalize_aliases("ayam,ayam potong,Chicken"), "ayam|ayam potong|chicken")

    def test_boolean_dan_ketersediaan(self):
        for raw in ["Y", "Ya", "Yes", "1", "TRUE", 1]:
            self.assertTrue(P.parse_bool(raw))
        self.assertIsNone(P.parse_bool(None))
        self.assertEqual(P.parse_availability("ready"), "tersedia")
        self.assertEqual(P.parse_availability("stok terbatas"), "terbatas")
        self.assertEqual(P.parse_availability("out of stock"), "habis")
        self.assertIsNone(P.parse_availability("?"))
        self.assertEqual(P.normalize_label(" Buat Draft Belanja "), "buat_draft_belanja")


if __name__ == "__main__":
    unittest.main()
