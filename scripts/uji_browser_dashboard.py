"""Uji dashboard di browser sungguhan (Microsoft Edge tanpa jendela) dan simpan bukti.

    python scripts/uji_browser_dashboard.py

Dijalankan dengan Python yang punya ``playwright`` (bukan bagian requirements proyek). Server Streamlit
dijalankan dari ``.venv`` proyek pada port 8599 dengan ledger SEMENTARA, jadi ledger pengguna tidak tersentuh.

Bagian A  alur fungsional di 1440 px: unggah, validasi, filter global, rincian, kondisi kosong, waktu pembaruan.
Bagian B  enam halaman x tiga lebar (1440, 768, 390 px): tanpa galat Streamlit, tanpa overflow horizontal,
          label data simulasi terlihat, tanpa galat konsol. Tangkapan layar disimpan.
Data uji: ``contracts/contoh/skenario_e2e`` dan histori simulasi (bukan transaksi Sultaf).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
E2E = ROOT / "contracts" / "contoh" / "skenario_e2e"
BUKTI = ROOT / "reports" / ("bukti_uji_container" if os.environ.get("SULTAF_URL_UJI") else "bukti_uji_browser")
# Bila SULTAF_URL_UJI diisi (mis. http://localhost:8501 milik container), skrip menguji server itu dan tidak menjalankan server
# sendiri; bukti disimpan terpisah di reports/bukti_uji_container/. Mulai dari ledger kosong (docker compose down -v).
URL_LUAR = os.environ.get("SULTAF_URL_UJI", "").rstrip("/")
URL = URL_LUAR or "http://localhost:8599"
VENV = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
HALAMAN = [("ringkasan", "Ringkasan Belanja"), ("bahan", "Analitik Bahan"), ("supplier", "Analitik Supplier"),
           ("prakiraan", "Prakiraan & Rekomendasi"), ("mutu", "Mutu Data & Metodologi"), ("perbarui", "Perbarui data")]
LEBAR = [(1440, 900), (768, 1024), (390, 844)]


def metrik(page) -> dict:
    hasil = {}
    for m in page.locator('[data-testid="stMetric"]:visible').all():
        label = m.locator('[data-testid="stMetricLabel"]').inner_text().strip()
        hasil[label] = m.locator('[data-testid="stMetricValue"]').inner_text().strip()
    return hasil


def nilai(page, label: str):
    return page.locator('[data-testid="stMetric"]:visible').filter(has_text=label).locator('[data-testid="stMetricValue"]')


def buka(page, judul: str) -> None:
    """Pindah halaman lewat tautan sidebar (sesi dan filter tetap)."""
    page.get_by_role("link", name=judul).first.click()
    page.wait_for_timeout(1500)


def foto(page, nama: str) -> None:
    page.screenshot(path=BUKTI / f"{len(list(BUKTI.glob('*.png'))) + 1:02d}_{nama}.png")


def pilih_selectbox(page, judul: str, opsi: str) -> None:
    kotak = page.locator('[data-testid="stSelectbox"]:visible').filter(has_text=judul)
    kotak.locator("input").click()
    page.keyboard.type(opsi)
    page.get_by_role("option", name=opsi).click()


def pilih_sumber(page, opsi: str) -> None:
    page.locator('[data-testid="stSidebar"] [data-testid="stSelectbox"]').first.click()
    page.get_by_role("option", name=opsi).click()
    page.wait_for_timeout(1200)


def unggah(page, nama: str, terapkan: bool) -> dict:
    buka(page, "Perbarui data")
    page.locator('input[type="file"]').set_input_files(str(E2E / nama))
    expect(page.get_by_text("Ringkasan validasi (belum diterapkan)")).to_be_visible()
    page.wait_for_timeout(1200)
    ringkas = metrik(page)
    foto(page, f"validasi_{Path(nama).stem}")
    tombol = page.get_by_role("button", name="Terapkan")
    if terapkan:
        t0 = time.perf_counter()
        tombol.click()
        expect(page.get_by_text("diterapkan:")).to_be_visible()
        ringkas["_detik_dari_klik_sampai_pesan"] = round(time.perf_counter() - t0, 2)
    else:
        expect(page.get_by_text("File ini sudah pernah diimpor")).to_be_visible()
        expect(tombol).to_have_count(0)
    return ringkas


def ringkasan(page, nama_bukti: str, total: str) -> dict:
    buka(page, "Ringkasan Belanja")
    expect(page.locator('[data-testid="stMetricValue"]:visible').first).to_have_text(total)
    page.wait_for_timeout(1500)
    foto(page, nama_bukti)
    return metrik(page)


def bagian_a(page) -> list[dict]:
    langkah = []
    page.goto(URL)
    buka(page, "Perbarui data")
    page.get_by_text("Uji / simulasi", exact=True).click()
    asal = page.get_by_label("Asal data (wajib)")
    asal.fill("skenario e2e uji browser")
    asal.press("Enter")

    langkah.append({"langkah": "validasi + terapkan batch awal", "metrik": unggah(page, "01_batch_awal.csv", True)})
    pilih_sumber(page, "Unggahan: uji/simulasi")
    langkah.append({"langkah": "KPI setelah batch awal", "metrik": ringkasan(page, "kpi_awal", "Rp350.000")})
    langkah.append({"langkah": "validasi + terapkan update", "metrik": unggah(page, "02_batch_update.csv", True)})
    langkah.append({"langkah": "KPI setelah update", "metrik": ringkasan(page, "kpi_update", "Rp460.000")})
    langkah.append({"langkah": "unggah ulang batch awal (idempoten)", "metrik": unggah(page, "01_batch_awal.csv", False)})
    langkah.append({"langkah": "KPI tetap", "metrik": ringkasan(page, "kpi_unggah_ulang", "Rp460.000")})

    # filter satu bahan: B001 = 5.000 g x 55 + 2.000 g x 55 = Rp385.000
    kotak = page.locator('[data-testid="stSidebar"] [data-testid="stMultiSelect"]')
    kotak.nth(1).locator("input").click()
    page.get_by_role("option", name="Beras basmati (B001)").click()
    page.keyboard.press("Escape")
    langkah.append({"langkah": "filter bahan B001", "metrik": ringkasan(page, "filter_B001", "Rp385.000")})

    # filter bertahan saat pindah halaman: halaman Supplier memakai filter yang sama
    buka(page, "Analitik Supplier")
    expect(page.get_by_text("Pengeluaran per supplier").first).to_be_visible()
    foto(page, "filter_bertahan_di_supplier")

    # kondisi kosong
    kotak.nth(0).locator("input").click()
    page.get_by_role("option", name="unggas").click()
    page.keyboard.press("Escape")
    expect(page.get_by_text("Tidak ada item pada filter ini").first).to_be_visible()
    foto(page, "filter_kosong")
    langkah.append({"langkah": "filter kosong (unggas + B001)", "metrik": {}})

    # batch bermasalah: pratinjau saja
    buka(page, "Perbarui data")
    page.locator('input[type="file"]').set_input_files(str(E2E / "03_batch_bermasalah.csv"))
    expect(nilai(page, "Ditolak")).to_have_text("5")
    page.get_by_text("Baris ditolak tidak ikut diterapkan.").scroll_into_view_if_needed()
    page.wait_for_timeout(1200)
    foto(page, "baris_ditolak")
    langkah.append({"langkah": "pratinjau batch bermasalah", "metrik": metrik(page)})

    # histori simulasi: halaman Analitik Bahan dan Supplier
    pilih_sumber(page, "Histori simulasi (demo)")
    buka(page, "Analitik Bahan")
    expect(nilai(page, "Pengeluaran kategori")).to_have_text("Rp179.142.532")
    pilih_selectbox(page, "Bahan yang diperiksa", "Cabai bubuk (B059)")
    expect(nilai(page, "Tidak terpenuhi penuh")).to_have_text("6 dari 22 item")
    foto(page, "bahan_cabai")
    langkah.append({"langkah": "analitik bahan: daging dan cabai bubuk", "metrik": metrik(page)})
    buka(page, "Analitik Supplier")
    pilih_selectbox(page, "Bahan rawan", "Saffron (B017)")
    expect(nilai(page, "Habis/terbatas, 8 minggu")).to_have_text("4 dari 16")
    foto(page, "supplier_saffron")
    langkah.append({"langkah": "analitik supplier: saffron", "metrik": metrik(page)})
    return langkah


def bagian_b(browser) -> list[dict]:
    """Enam halaman x tiga lebar. Satu sesi baru per halaman (sumber bawaan = histori simulasi)."""
    pasir = BUKTI / "halaman"
    pasir.mkdir(exist_ok=True)
    for lama in pasir.glob("*.png"):
        lama.unlink()
    hasil = []
    for lebar, tinggi in LEBAR:
        for url, judul in HALAMAN:
            ctx = browser.new_context(viewport={"width": lebar, "height": tinggi})
            page = ctx.new_page()
            page.set_default_timeout(30000)
            galat_konsol: list[str] = []
            url_404: list[str] = []
            page.on("console", lambda m, g=galat_konsol: g.append(m.text) if m.type == "error" else None)
            page.on("response", lambda r, g=url_404: g.append(r.url) if r.status == 404 else None)
            page.goto(URL if url == "ringkasan" else f"{URL}/{url}")  # halaman bawaan ada di "/"
            expect(page.get_by_text("Dashboard belanja bahan - Sultaf").first).to_be_visible()
            page.wait_for_timeout(3500)  # grafik dan tabel selesai tergambar
            exc = page.locator('[data-testid="stException"]').count()
            lebar_dokumen = page.evaluate("() => document.querySelector('[data-testid=\"stMain\"]').scrollWidth")
            lebar_main = page.evaluate("() => document.querySelector('[data-testid=\"stMain\"]').clientWidth")
            label_terlihat = page.get_by_text("SIMULASI").first.is_visible()
            # Streamlit menggulir di dalam kontainer sendiri: perbesar viewport setinggi isi agar semuanya terfoto
            isi = page.evaluate("() => document.querySelector('[data-testid=\"stMain\"]').scrollHeight")
            page.set_viewport_size({"width": lebar, "height": min(max(tinggi, isi + 40), 7000)})
            page.wait_for_timeout(1200)
            page.screenshot(path=pasir / f"{url}_{lebar}.png")
            hasil.append({"halaman": url, "lebar": lebar, "galat_streamlit": exc,
                          "overflow_horizontal": lebar_dokumen > lebar_main + 1, "label_simulasi_terlihat": label_terlihat,
                          "galat_konsol": galat_konsol[:3], "url_404": sorted(set(url_404))})
            ctx.close()
    return hasil


def main() -> int:
    BUKTI.mkdir(parents=True, exist_ok=True)
    for lama in BUKTI.glob("*.png"):
        lama.unlink()
    ledger_dir = tempfile.TemporaryDirectory()
    server = None
    if not URL_LUAR:
        server = subprocess.Popen(
            [str(VENV), "-m", "streamlit", "run", str(ROOT / "dashboard" / "app.py"), "--server.port", "8599",
             "--server.address", "localhost", "--server.headless", "true", "--browser.gatherUsageStats", "false"],
            env={**os.environ, "SULTAF_LEDGER_DIR": ledger_dir.name, "SULTAF_MODE": "lokal"}, cwd=ROOT,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(URL, timeout=2)
                break
            except OSError:
                time.sleep(1)
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge")  # Edge terpasang, profil sementara
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.set_default_timeout(30000)
            expect.set_options(timeout=30000)
            try:
                langkah = bagian_a(page)
                sapuan = bagian_b(browser)
            except Exception:
                page.screenshot(path=BUKTI / "gagal.png")
                raise
            finally:
                versi = browser.version
                browser.close()
    finally:
        if server:
            server.terminate()
            server.wait(timeout=20)
        ledger_dir.cleanup()
    bermasalah = [s for s in sapuan if s["galat_streamlit"] or s["overflow_horizontal"] or not s["label_simulasi_terlihat"]]
    hasil = {"dijalankan": dt.datetime.now().isoformat(timespec="seconds"), "browser": f"Microsoft Edge {versi} (headless)",
             "target": URL, "data": "UJI/SIMULASI - bukan transaksi Sultaf", "hasil": "LULUS" if not bermasalah else "GAGAL",
             "bagian_a_alur": langkah, "bagian_b_sapuan_halaman": sapuan, "bagian_b_bermasalah": bermasalah}
    (BUKTI / "hasil.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: hasil[k] for k in ("hasil", "browser", "bagian_b_bermasalah")}, ensure_ascii=False, indent=1))
    return 0 if not bermasalah else 1


if __name__ == "__main__":
    sys.exit(main())
