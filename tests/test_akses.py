"""Mode akses dan login backend (tanpa jaringan: pembuka HTTP dipalsukan)."""

import io
import json
import sys
import unittest
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sultaf_ds import akses as A  # noqa: E402
from sultaf_ds import api_client as C  # noqa: E402


class Balasan:
    def __init__(self, data):
        self.b = json.dumps(data).encode()

    def read(self):
        return self.b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def buka_ok(user_role="MANAJEMEN"):
    def f(req, timeout=0):
        body = json.loads(req.data.decode())
        assert req.get_method() == "POST" and req.full_url.endswith("/api/auth/login")
        assert body == {"username": "budi", "password": "rahasia-uji"}
        return Balasan({"token": "jwt.token.uji", "user": {"id": 3, "nama": "Budi", "username": "budi", "role": user_role}})
    return f


def buka_http(kode):
    def f(req, timeout=0):
        raise urllib.error.HTTPError(req.full_url, kode, "x", {}, io.BytesIO(b"{}"))
    return f


class TestMode(unittest.TestCase):
    def test_bawaan_dan_nilai_salah_jatuh_ke_publik(self):
        for env in ({}, {"SULTAF_MODE": ""}, {"SULTAF_MODE": "manajmen"}, {"SULTAF_MODE": "PUBLIK"}, {"SULTAF_MODE": "admin"}):
            self.assertEqual(A.mode_dari_env(env), "publik", env)

    def test_mode_dikenal(self):
        self.assertEqual(A.mode_dari_env({"SULTAF_MODE": "lokal"}), "lokal")
        self.assertEqual(A.mode_dari_env({"SULTAF_MODE": " Manajemen "}), "manajemen")


class TestMasuk(unittest.TestCase):
    def test_berhasil_untuk_manajemen(self):
        token, user = C.masuk("http://api.uji/", "budi", "rahasia-uji", buka=buka_ok())
        self.assertEqual(token, "jwt.token.uji")
        self.assertEqual(user["role"], "MANAJEMEN")
        self.assertNotIn("passwordHash", user)

    def test_peran_lain_ditolak_walau_kata_sandi_benar(self):
        for role in ("KOKI", "LOGISTIK"):
            with self.assertRaises(C.AutentikasiError) as cm:
                C.masuk("http://api.uji", "budi", "rahasia-uji", buka=buka_ok(role))
            self.assertIn(role, str(cm.exception))

    def test_kata_sandi_salah_terkunci_dan_jaringan(self):
        with self.assertRaises(C.AutentikasiError) as cm:
            C.masuk("http://api.uji", "budi", "rahasia-uji", buka=buka_http(401))
        self.assertNotIn("rahasia-uji", str(cm.exception))
        with self.assertRaises(C.AutentikasiError) as cm:
            C.masuk("http://api.uji", "budi", "rahasia-uji", buka=buka_http(423))
        self.assertIn("terkunci", str(cm.exception))
        with self.assertRaises(C.JaringanError):
            C.masuk("http://api.uji", "budi", "rahasia-uji", buka=buka_http(500))

        def mati(req, timeout=0):
            raise urllib.error.URLError("down")
        with self.assertRaises(C.JaringanError) as cm:
            C.masuk("http://api.uji", "budi", "rahasia-uji", buka=mati)
        self.assertNotIn("rahasia-uji", str(cm.exception))

    def test_masukan_dan_respons_tidak_sah(self):
        with self.assertRaises(C.AutentikasiError):
            C.masuk("http://api.uji", " ", "", buka=buka_ok())
        with self.assertRaises(C.KonfigurasiError):
            C.masuk("ftp://api.uji", "budi", "x", buka=buka_ok())
        with self.assertRaises(C.SkemaError):
            C.masuk("http://api.uji", "budi", "rahasia-uji", buka=lambda r, timeout=0: Balasan({"token": "t"}))


if __name__ == "__main__":
    unittest.main()
