"""Uji klien backend: konfigurasi, autentikasi, retry, skema. Tanpa jaringan nyata (penyuap ``buka``)."""

import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds import api_client as C  # noqa: E402

FX = ROOT / "tests" / "fixtures" / "api"
K = C.Konfigurasi("http://api.test:3110", "rahasia-uji", None, "UJI")


class Resp:
    def __init__(self, isi):
        self.isi = isi

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.isi if isinstance(self.isi, bytes) else json.dumps(self.isi).encode()


def http_error(kode):
    return urllib.error.HTTPError("http://x", kode, "x", {}, io.BytesIO(b"{}"))


class TestKonfigurasi(unittest.TestCase):
    def test_nonaktif_bila_url_kosong(self):
        self.assertIsNone(C.konfigurasi_dari_env({}))

    def test_wajib_ada_kredensial_dan_url_sah(self):
        with self.assertRaises(C.KonfigurasiError):
            C.konfigurasi_dari_env({"SULTAF_API_URL": "http://a:1"})
        with self.assertRaises(C.KonfigurasiError):
            C.konfigurasi_dari_env({"SULTAF_API_URL": "ftp://a", "SULTAF_API_KEY": "k"})
        with self.assertRaises(C.KonfigurasiError):
            C.konfigurasi_dari_env({"SULTAF_API_URL": "http://a:1", "SULTAF_API_KEY": "k", "SULTAF_API_TIMEOUT": "abc"})

    def test_label_bawaan_hati_hati_dan_url_dirapikan(self):
        k = C.konfigurasi_dari_env({"SULTAF_API_URL": "http://a:1/", "SULTAF_API_KEY": "k"})
        self.assertEqual((k.url, k.label, k.timeout), ("http://a:1", C.LABEL_BAWAAN, 10.0))
        self.assertIn("belum diverifikasi", k.label)

    def test_rahasia_tidak_muncul_di_repr_pesan_error(self):
        with self.assertRaises(C.AutentikasiError) as cm:
            C.ambil_json(K, "/api/barang", buka=lambda *a, **kw: (_ for _ in ()).throw(http_error(401)))
        self.assertNotIn("rahasia-uji", str(cm.exception))


class TestAmbil(unittest.TestCase):
    def test_header_kunci_dan_token(self):
        dilihat = {}

        def buka(req, timeout):
            dilihat.update(req.headers)
            dilihat["timeout"] = timeout
            return Resp([])
        C.ambil_json(K, "/api/barang", buka=buka)
        self.assertEqual(dilihat["X-api-key"], "rahasia-uji")
        self.assertEqual(dilihat["timeout"], 10.0)
        C.ambil_json(C.Konfigurasi("http://a:1", None, "jwt-uji", "UJI"), "/api/barang", buka=buka)
        self.assertEqual(dilihat["Authorization"], "Bearer jwt-uji")

    def test_retry_untuk_5xx_lalu_berhasil(self):
        n = {"i": 0}

        def buka(req, timeout):
            n["i"] += 1
            if n["i"] < 3:
                raise http_error(503)
            return Resp([{"id": 1}])
        self.assertEqual(C.ambil_json(K, "/x", jeda=0, buka=buka), [{"id": 1}])
        self.assertEqual(n["i"], 3)

    def test_tidak_retry_untuk_403_dan_404(self):
        n = {"i": 0}

        def buka(req, timeout):
            n["i"] += 1
            raise http_error(403)
        with self.assertRaises(C.AutentikasiError):
            C.ambil_json(K, "/x", jeda=0, buka=buka)
        self.assertEqual(n["i"], 1)
        with self.assertRaises(C.JaringanError):
            C.ambil_json(K, "/x", jeda=0, buka=lambda *a, **kw: (_ for _ in ()).throw(http_error(404)))

    def test_jaringan_putus_menyerah_setelah_percobaan(self):
        n = {"i": 0}

        def buka(req, timeout):
            n["i"] += 1
            raise urllib.error.URLError("refused")
        with self.assertRaises(C.JaringanError) as cm:
            C.ambil_json(K, "/x", percobaan=3, jeda=0, buka=buka)
        self.assertEqual(n["i"], 3)
        self.assertIn("api.test:3110", str(cm.exception))

    def test_bukan_json(self):
        with self.assertRaises(C.SkemaError):
            C.ambil_json(K, "/x", buka=lambda *a, **kw: Resp(b"<html>"))


class TestSkema(unittest.TestCase):
    def test_fixture_asli_lolos(self):
        for nama in C.RUTE:
            data = json.loads((FX / f"{nama}.json").read_text("utf-8"))["data"]
            self.assertEqual(C.periksa_skema(nama, data), data)

    def test_tolak_bukan_array_dan_kunci_hilang(self):
        with self.assertRaises(C.SkemaError):
            C.periksa_skema("barang", {"error": "x"})
        with self.assertRaises(C.SkemaError):
            C.periksa_skema("barang", [{"id": 1, "nama": "a"}])          # satuan hilang
        with self.assertRaises(C.SkemaError):
            C.periksa_skema("barang_masuk", [{"id": 1, "id_toko": 1, "tanggal": "2026-12-01",
                                              "items": [{"id_barang": 1, "jumlah": 1}]}])  # harga_dibayar hilang

    def test_batas_baris(self):
        with self.assertRaises(C.SkemaError):
            C.periksa_skema("barang", [{"id": i, "nama": "a", "satuan": "g"} for i in range(C.MAKS_BARIS + 1)])


if __name__ == "__main__":
    unittest.main()
