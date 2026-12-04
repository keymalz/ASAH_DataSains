"""Parser kecil untuk nilai kotor di workbook Sultaf.

Setiap fungsi mengembalikan nilai bersih atau ``None``. ``None`` berarti
"tidak diketahui". Fungsi di sini tidak pernah mengubah nilai kosong menjadi 0.
Aturan parsing dijelaskan di README dan diuji di ``tests/test_parsers.py``.
"""

from __future__ import annotations

import datetime as dt
import math
import re
from dataclasses import dataclass

# Nilai yang dianggap kosong di sumber mentah.
NULL_TOKENS = {"", "-", "--", "n/a", "na", "nan", "none", "null", "?", "tidak ada data"}

EXCEL_EPOCH = dt.date(1899, 12, 30)  # epoch serial Excel (sistem 1900, Windows)


def is_blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    return isinstance(value, str) and value.strip().lower() in NULL_TOKENS


# ---------------------------------------------------------------- teks / nama
_STRAY_EDGE = re.compile(r"^[\s./_\\|*~-]+|[\s./_\\|*~-]+$")


def clean_text(value) -> str | None:
    """Rapikan spasi dan karakter nyasar di awal/akhir. Isi tengah tidak diubah."""
    if is_blank(value):
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    text = _STRAY_EDGE.sub("", text).strip()
    return text or None


def normalize_case(text: str | None, style: str) -> str | None:
    """Samakan gaya huruf hanya bila sumber SELURUHNYA kapital atau kecil.

    ``style`` = "sentence" (Beras basmati) atau "title" (Nasi Kebuli Kambing).
    Nama yang sudah bercampur huruf besar-kecil dibiarkan agar singkatan dan
    nama diri tidak rusak.
    """
    if text is None:
        return None
    letters = [c for c in text if c.isalpha()]
    if letters and (all(c.isupper() for c in letters) or all(c.islower() for c in letters)):
        lowered = text.lower()
        if style == "title":
            return " ".join(w[:1].upper() + w[1:] for w in lowered.split(" "))
        return lowered[:1].upper() + lowered[1:]
    return text


def match_key(text: str | None) -> str | None:
    """Kunci pencocokan nama: huruf kecil, tanpa tanda baca, spasi tunggal."""
    if text is None:
        return None
    text = re.sub(r"[^0-9a-z' ]+", " ", str(text).lower())
    return re.sub(r"\s+", " ", text).strip() or None


def normalize_aliases(value) -> str | None:
    """Alias dipisah ``|``, ``,`` atau ``/`` -> huruf kecil dipisah ``|`` unik."""
    if is_blank(value):
        return None
    parts = re.split(r"\s*[|,/;]\s*", str(value))
    seen: list[str] = []
    for part in parts:
        item = clean_text(part)
        if item:
            item = item.lower()
            if item not in seen:
                seen.append(item)
    return "|".join(seen) or None


# ---------------------------------------------------------------- boolean
_TRUE = {"y", "ya", "yes", "true", "1", "t", "benar"}
_FALSE = {"n", "no", "tidak", "false", "0", "f", "salah"}


def parse_bool(value) -> bool | None:
    if is_blank(value):
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return {1: True, 0: False}.get(int(value)) if float(value).is_integer() else None
    token = str(value).strip().lower()
    if token in _TRUE:
        return True
    if token in _FALSE:
        return False
    return None


# ---------------------------------------------------------------- ketersediaan
AVAIL_MAP = {
    "tersedia": {"y", "ya", "yes", "ada", "ready", "tersedia", "available", "stok ada", "ready stok"},
    "terbatas": {"terbatas", "stok terbatas", "limited", "sedikit", "tinggal sedikit", "hampir habis"},
    "habis": {"n", "no", "kosong", "habis", "tidak", "tidak ada", "sold out", "out of stock", "stok habis", "out", "empty"},
}


def parse_availability(value) -> str | None:
    """Kembalikan ``tersedia`` / ``terbatas`` / ``habis`` / ``None`` (tidak diketahui)."""
    if is_blank(value):
        return None
    token = re.sub(r"\s+", " ", str(value).strip().lower())
    for label, tokens in AVAIL_MAP.items():
        if token in tokens:
            return label
    return None


# ---------------------------------------------------------------- harga
_RB = re.compile(r"^(?P<num>\d+(?:[.,]\d+)?)\s*(?:rb|ribu|k)$")
_THOUSANDS = re.compile(r"^\d{1,3}(?:([.,])\d{3})(?:\1\d{3})*$")
_THOUSANDS_DEC = re.compile(r"^\d{1,3}(?:([.,])\d{3})+([.,])\d{1,2}$")
_DECIMAL = re.compile(r"^\d+(?:[.,]\d{1,2})?$")


def parse_price(value) -> float | None:
    """Parse harga Rupiah. Contoh sah: ``Rp 55.000``, ``55rb``, ``55000.00``, ``Rp51,000``.

    Aturan:
    * ``rb``/``ribu``/``k`` -> dikali 1.000 (``52,5rb`` = 52.500).
    * Pemisah ``.`` atau ``,`` yang diikuti tepat 3 digit = pemisah ribuan.
    * Pemisah yang diikuti 1-2 digit = desimal.
    * Nilai kosong / tidak dikenal -> ``None``; nilai <= 0 -> ``None``.
    """
    if is_blank(value):
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        number = float(value)
        return number if number > 0 and math.isfinite(number) else None
    token = str(value).strip().lower()
    token = re.sub(r"^rp\.?\s*", "", token)
    token = token.replace(" ", "").rstrip("-").removesuffix(",-").removesuffix(".-")
    token = token.split("/")[0]  # "55000/kg" -> "55000"
    number: float | None = None
    m = _RB.match(token)
    if m:
        number = float(m.group("num").replace(",", ".")) * 1000
    elif _THOUSANDS_DEC.match(token):
        m2 = _THOUSANDS_DEC.match(token)
        thou, dec = m2.group(1), m2.group(2)
        if thou != dec:
            number = float(token.replace(thou, "").replace(dec, "."))
    elif _THOUSANDS.match(token):
        number = float(re.sub(r"[.,]", "", token))
    elif _DECIMAL.match(token):
        number = float(token.replace(",", "."))
    if number is None or number <= 0:
        return None
    return number


# ---------------------------------------------------------------- satuan
@dataclass(frozen=True)
class Unit:
    code: str        # satuan kanonik: g, ml, butir, ...
    dimension: str   # massa | volume | jumlah
    factor: float    # faktor ke satuan dasar dimensi (g, ml, atau unit itu sendiri)


_MASS = {"g": 1, "gr": 1, "grm": 1, "gram": 1, "grams": 1, "kg": 1000, "kilo": 1000,
         "kilogram": 1000, "ons": 100, "on": 100, "mg": 0.001}
_VOLUME = {"ml": 1, "mili": 1, "mililiter": 1, "cc": 1, "l": 1000, "lt": 1000, "ltr": 1000,
           "liter": 1000, "litre": 1000}
_COUNT = {"butir": "butir", "btr": "butir", "pcs": "pcs", "pc": "pcs", "buah": "buah",
          "bh": "buah", "lembar": "lembar", "lbr": "lembar", "ikat": "ikat", "iket": "ikat",
          "siung": "siung", "batang": "batang", "btg": "batang", "pak": "pak", "pack": "pak",
          "bungkus": "bungkus", "bks": "bungkus", "kaleng": "kaleng", "botol": "botol",
          "sachet": "sachet", "papan": "papan", "tray": "tray", "sisir": "sisir", "porsi": "porsi"}


def parse_unit(value) -> Unit | None:
    """Kenali satuan, termasuk satuan berkelipatan seperti ``100g`` atau ``/kg``."""
    if is_blank(value):
        return None
    token = str(value).strip().lower().lstrip("/").replace(" ", "")
    token = token.rstrip(".")
    m = re.match(r"^(\d+(?:[.,]\d+)?)?([a-z]+)$", token)
    if not m:
        return None
    mult = float(m.group(1).replace(",", ".")) if m.group(1) else 1.0
    name = m.group(2)
    if name in _MASS:
        return Unit("g" if mult == 1 and _MASS[name] == 1 else _unit_code(mult, name), "massa", mult * _MASS[name])
    if name in _VOLUME:
        return Unit("ml" if mult == 1 and _VOLUME[name] == 1 else _unit_code(mult, name), "volume", mult * _VOLUME[name])
    if name in _COUNT:
        code = _COUNT[name]
        return Unit(code if mult == 1 else f"{mult:g}{code}", f"jumlah:{code}", mult)
    return None


def _unit_code(mult: float, name: str) -> str:
    canonical = {"gr": "g", "grm": "g", "gram": "g", "grams": "g", "kilo": "kg", "kilogram": "kg",
                 "on": "ons", "lt": "l", "ltr": "l", "liter": "l", "litre": "l", "mili": "ml",
                 "mililiter": "ml"}.get(name, name)
    return canonical if mult == 1 else f"{mult:g}{canonical}"


def canonical_unit(value) -> str | None:
    unit = parse_unit(value)
    return unit.code if unit else None


def conversion_factor(from_unit, to_unit) -> float | None:
    """Faktor pengali dari ``from_unit`` ke ``to_unit``. ``None`` bila konversi tidak sah.

    Konversi hanya sah di dalam dimensi yang sama: massa ke massa, volume ke
    volume, atau satuan hitung yang identik. ml <-> g dan kg <-> butir ditolak
    karena butuh massa jenis / berat per butir yang tidak ada di data.
    """
    a = from_unit if isinstance(from_unit, Unit) else parse_unit(from_unit)
    b = to_unit if isinstance(to_unit, Unit) else parse_unit(to_unit)
    if a is None or b is None or a.dimension != b.dimension:
        return None
    return a.factor / b.factor


_QTY_WITH_UNIT = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*([a-zA-Z/]+[a-zA-Z]*)?\s*$")


def parse_quantity(value) -> tuple[float | None, str | None]:
    """Pisahkan angka dan satuan yang menempel: ``"0.5 kg"`` -> ``(0.5, "kg")``.

    Angka tanpa satuan -> ``(angka, None)``. Bentuk tak dikenal -> ``(None, None)``.
    """
    if is_blank(value):
        return None, None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        number = float(value)
        return (number if math.isfinite(number) else None), None
    m = _QTY_WITH_UNIT.match(str(value))
    if not m:
        return None, None
    number = float(m.group(1).replace(",", "."))
    unit = m.group(2)
    if unit and parse_unit(unit) is None:
        return None, None
    return number, (canonical_unit(unit) if unit else None)


def parse_count(value) -> int | None:
    """Angka bulat dari teks seperti ``"10 porsi"`` / ``"10 pax"``."""
    if is_blank(value):
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return int(value) if float(value).is_integer() and value > 0 else None
    m = re.match(r"^\s*(\d+)\s*(porsi|pax|orang|org|serving)?\s*$", str(value).lower())
    return int(m.group(1)) if m and int(m.group(1)) > 0 else None


# ---------------------------------------------------------------- tanggal
_MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "mei": 5, "jun": 6, "jul": 7,
           "aug": 8, "agu": 8, "agt": 8, "ags": 8, "sep": 9, "oct": 10, "okt": 10, "nov": 11,
           "dec": 12, "des": 12}


@dataclass(frozen=True)
class ParsedDate:
    value: dt.date | None
    rule: str  # nama aturan yang dipakai, untuk jejak audit


def parse_date(value) -> ParsedDate:
    """Parse tanggal campuran. Format angka diasumsikan hari-bulan-tahun (gaya Indonesia).

    Format yang dikenali: objek date/datetime, serial Excel (mis. 46034),
    ``YYYY-MM-DD``, ``YYYY/MM/DD``, ``DD/MM/YYYY``, ``DD-MM-YYYY``, ``DD Mon YYYY``
    (nama bulan Inggris atau Indonesia). Serial di luar 2000-2100 ditolak.
    """
    if is_blank(value):
        return ParsedDate(None, "kosong")
    if isinstance(value, dt.datetime):
        return ParsedDate(value.date(), "datetime_excel")
    if isinstance(value, dt.date):
        return ParsedDate(value, "date_excel")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return _from_serial(float(value))
    text = str(value).strip()
    if re.fullmatch(r"\d{5}(?:\.0+)?", text):
        return _from_serial(float(text))
    m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[ T].*)?", text)
    if m:
        return _safe(int(m.group(1)), int(m.group(2)), int(m.group(3)), "iso_ymd")
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", text)
    if m:
        return _safe(int(m.group(3)), int(m.group(2)), int(m.group(1)), "dmy_angka")
    m = re.fullmatch(r"(\d{1,2})[\s-]+([A-Za-z]{3,})\.?[\s-]+(\d{4})", text)
    if m and m.group(2)[:3].lower() in _MONTHS:
        return _safe(int(m.group(3)), _MONTHS[m.group(2)[:3].lower()], int(m.group(1)), "dmy_nama_bulan")
    return ParsedDate(None, "tidak_dikenali")


def alternative_month_first(value) -> dt.date | None:
    """Bacaan BULAN-hari-tahun untuk tanggal angka yang ambigu, untuk audit.

    ``"03/02/2026"`` dibaca pipeline sebagai 3 Feb; bacaan alternatifnya 2 Mar.
    Mengembalikan ``None`` bila teks bukan format angka hari-bulan, bila hari
    atau bulan > 12 (tidak ambigu), atau bila hari == bulan (dua bacaan sama).
    """
    if is_blank(value) or not isinstance(value, str):
        return None
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", value.strip())
    if not m:
        return None
    first, second, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if first > 12 or second > 12 or first == second:
        return None
    try:
        return dt.date(year, first, second)
    except ValueError:
        return None


def _from_serial(serial: float) -> ParsedDate:
    if not 36526 <= serial <= 73051:  # 2000-01-01 .. 2100-01-01
        return ParsedDate(None, "serial_di_luar_rentang")
    return ParsedDate(EXCEL_EPOCH + dt.timedelta(days=int(serial)), "serial_excel")


def _safe(year: int, month: int, day: int, rule: str) -> ParsedDate:
    try:
        return ParsedDate(dt.date(year, month, day), rule)
    except ValueError:
        return ParsedDate(None, f"{rule}_tidak_valid")


# ---------------------------------------------------------------- label intent
def normalize_label(value) -> str | None:
    if is_blank(value):
        return None
    return re.sub(r"[\s-]+", "_", str(value).strip().lower()).strip("_") or None
