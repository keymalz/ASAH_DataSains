"""Klien HTTP baca-saja ke backend Full-stack (``asah_api``). Hanya pustaka standar; tidak menyimpan rahasia.

Konfigurasi dari environment (tidak pernah dari berkas di repo):

* ``SULTAF_API_URL``   alamat dasar, mis. ``http://localhost:3110`` (di Docker: ``http://host.docker.internal:3110``);
* ``SULTAF_API_KEY``   kunci layanan (header ``X-API-Key``); atau ``SULTAF_API_TOKEN`` (JWT, header ``Authorization``);
* ``SULTAF_API_LABEL`` label asal data yang ditampilkan di dashboard (wajib bermakna; ada nilai bawaan yang hati-hati);
* ``SULTAF_API_TIMEOUT`` detik per permintaan (bawaan 10).

Hanya metode GET ke tiga rute yang dipakai DS. Kesalahan dibedakan: konfigurasi, autentikasi/izin, jaringan, skema.
Backend saat ini mengembalikan array lengkap tanpa paginasi; klien tetap memberi batas baris (``MAKS_BARIS``)
supaya respons yang tidak wajar tidak memenuhi memori, dan menolak respons yang bukan array.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import urlparse

LABEL_BAWAAN = "DATA BACKEND (asal dan kelengkapan belum diverifikasi DS)"
MAKS_BARIS = 100_000
RUTE = {"barang": "/api/barang", "pesanan": "/api/pesanan", "barang_masuk": "/api/barang-masuk"}

# Kunci minimum yang dibutuhkan adapter. Kunci tambahan dari backend diabaikan; kunci hilang = error skema.
SKEMA = {
    "barang": {"id", "nama", "satuan"},
    "pesanan": {"id", "tanggal", "status", "items"},
    "barang_masuk": {"id", "id_toko", "tanggal", "items"},
}
SKEMA_ITEM = {"pesanan": {"id_barang", "jumlah"}, "barang_masuk": {"id_barang", "jumlah", "harga_dibayar"}}


class ApiError(Exception):
    """Dasar semua kegagalan klien. ``jenis`` dipakai dashboard untuk pesan yang sesuai."""
    jenis = "api"


class KonfigurasiError(ApiError):
    jenis = "konfigurasi"


class AutentikasiError(ApiError):
    jenis = "autentikasi"


class JaringanError(ApiError):
    jenis = "jaringan"


class SkemaError(ApiError):
    jenis = "skema"


@dataclass(frozen=True)
class Konfigurasi:
    url: str
    kunci: str | None
    token: str | None
    label: str
    timeout: float = 10.0

    @property
    def host(self) -> str:
        return urlparse(self.url).netloc


def konfigurasi_dari_env(env: dict | None = None) -> Konfigurasi | None:
    """``None`` bila ``SULTAF_API_URL`` kosong (mode backend nonaktif). Salah konfigurasi -> KonfigurasiError."""
    e = os.environ if env is None else env
    url = (e.get("SULTAF_API_URL") or "").strip().rstrip("/")
    if not url:
        return None
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.netloc:
        raise KonfigurasiError("SULTAF_API_URL harus berbentuk http(s)://host[:port]")
    kunci = (e.get("SULTAF_API_KEY") or "").strip() or None
    token = (e.get("SULTAF_API_TOKEN") or "").strip() or None
    if not (kunci or token):
        raise KonfigurasiError("Isi SULTAF_API_KEY (kunci layanan) atau SULTAF_API_TOKEN lewat environment")
    try:
        timeout = float(e.get("SULTAF_API_TIMEOUT") or 10)
    except ValueError as exc:
        raise KonfigurasiError("SULTAF_API_TIMEOUT harus angka (detik)") from exc
    if not 0 < timeout <= 120:
        raise KonfigurasiError("SULTAF_API_TIMEOUT harus di antara 0 dan 120 detik")
    return Konfigurasi(url, kunci, token, (e.get("SULTAF_API_LABEL") or "").strip() or LABEL_BAWAAN, timeout)


def masuk(url: str, username: str, password: str, peran_wajib: str = "MANAJEMEN", timeout: float = 10.0,
          buka=urllib.request.urlopen) -> tuple[str, dict]:
    """Login ke ``POST /api/auth/login``. Mengembalikan (token, user). Menolak bila peran bukan ``peran_wajib``.

    Kata sandi tidak pernah dimasukkan ke pesan kesalahan. Kunci akun dan kegagalan berulang ditangani backend (HTTP 423).
    """
    url = (url or "").strip().rstrip("/")
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.netloc:
        raise KonfigurasiError("SULTAF_API_URL harus berbentuk http(s)://host[:port]")
    if not username.strip() or not password:
        raise AutentikasiError("Isi username dan password")
    req = urllib.request.Request(url + "/api/auth/login", method="POST",
                                 data=json.dumps({"username": username.strip(), "password": password}).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "Accept": "application/json"})
    try:
        with buka(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 423:
            raise AutentikasiError("Akun sementara terkunci karena terlalu banyak percobaan. Coba lagi nanti.") from e
        if e.code in (400, 401, 403):
            raise AutentikasiError("Username atau password salah") from e
        raise JaringanError(f"Backend membalas HTTP {e.code} saat login") from e
    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
        raise JaringanError(f"Backend tidak terjangkau di {u.netloc}") from e
    except json.JSONDecodeError as e:
        raise SkemaError("Respons login bukan JSON yang sah") from e
    token = data.get("token") if isinstance(data, dict) else None
    user = data.get("user") if isinstance(data, dict) else None
    if not isinstance(token, str) or not token or not isinstance(user, dict) or "role" not in user:
        raise SkemaError("Respons login tidak berisi token dan peran")
    if user["role"] != peran_wajib:
        raise AutentikasiError(f"Akun ini berperan {user['role']}; dashboard manajemen hanya untuk {peran_wajib}")
    return token, {"nama": user.get("nama"), "username": user.get("username"), "role": user["role"]}


def _header(k: Konfigurasi) -> dict:
    h = {"Accept": "application/json"}
    if k.kunci:
        h["X-API-Key"] = k.kunci
    else:
        h["Authorization"] = f"Bearer {k.token}"
    return h


def ambil_json(k: Konfigurasi, jalur: str, percobaan: int = 3, jeda: float = 0.5, buka=urllib.request.urlopen):
    """GET dengan retry untuk kegagalan sementara (jaringan, 5xx). 401/403/404 tidak diulang."""
    terakhir: Exception | None = None
    for n in range(percobaan):
        try:
            req = urllib.request.Request(k.url + jalur, headers=_header(k), method="GET")
            with buka(req, timeout=k.timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise AutentikasiError(f"Backend menolak kredensial (HTTP {e.code}) untuk {jalur}") from e
            if e.code < 500:
                raise JaringanError(f"Backend membalas HTTP {e.code} untuk {jalur}") from e
            terakhir = e
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            terakhir = e
        except json.JSONDecodeError as e:
            raise SkemaError(f"Respons {jalur} bukan JSON yang sah") from e
        if n < percobaan - 1:
            time.sleep(jeda * (2 ** n))
    raise JaringanError(f"Backend tidak terjangkau di {k.host} setelah {percobaan} percobaan: {terakhir}")


def periksa_skema(nama: str, data) -> list[dict]:
    if not isinstance(data, list):
        raise SkemaError(f"{RUTE[nama]} harus berupa array, bukan {type(data).__name__}")
    if len(data) > MAKS_BARIS:
        raise SkemaError(f"{RUTE[nama]} mengembalikan {len(data)} baris (batas {MAKS_BARIS}); perlu paginasi di backend")
    for i, baris in enumerate(data):
        hilang = SKEMA[nama] - set(baris)
        if hilang:
            raise SkemaError(f"{RUTE[nama]}[{i}] kehilangan kunci {sorted(hilang)}")
        for j, it in enumerate(baris.get("items", []) if nama in SKEMA_ITEM else []):
            hilang = SKEMA_ITEM[nama] - set(it)
            if hilang:
                raise SkemaError(f"{RUTE[nama]}[{i}].items[{j}] kehilangan kunci {sorted(hilang)}")
    return data


def ambil_semua(k: Konfigurasi, **kw) -> dict:
    """Ambil tiga rute + stempel waktu. Hasil: ``{"barang", "pesanan", "barang_masuk", "diambil_pada", "sumber", "label"}``."""
    hasil = {n: periksa_skema(n, ambil_json(k, j, **kw)) for n, j in RUTE.items()}
    hasil.update(diambil_pada=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), sumber=k.host,
                 label=k.label)
    return hasil
