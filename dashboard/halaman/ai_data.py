"""Read exported AE predictions and call the authenticated AE service from the server."""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

BUNDLE = Path(__file__).resolve().parents[2] / "outputs/integration/ae_models.json"


def load_bundle():
    payload = json.loads(BUNDLE.read_text(encoding="utf8"))
    if payload.get("schema_version") != "1.0" or not isinstance(payload.get("reviews"), list):
        raise ValueError("Format paket hasil AE tidak didukung.")
    return payload


def call_service(path, payload, timeout=25):
    base = os.getenv("SULTAF_AE_URL", "").strip().rstrip("/")
    token = os.getenv("SULTAF_AE_TOKEN", "").strip()
    if not base or not token:
        raise ValueError("Layanan analisis langsung belum dikonfigurasi di server dashboard.")
    request = urllib.request.Request(base + "/api/v1/" + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "X-Service-Token": token})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result = json.load(response)
    except urllib.error.HTTPError as error:
        raise ValueError("Layanan AE belum bisa memproses permintaan. Status HTTP " + str(error.code)) from None
    except (OSError, ValueError):
        raise ValueError("Layanan AE sedang tidak tersedia. Coba lagi nanti.") from None
    if not isinstance(result, dict):
        raise ValueError("Respons layanan AE tidak valid.")
    return result


def predict_review(text):
    result = call_service("sentiment/analyze", {"message": text}, timeout=12)
    if result.get("label") not in {"positive", "negative"} or not isinstance(result.get("confidence"), (float, int)):
        raise ValueError("Respons analisis AE tidak valid.")
    return result
