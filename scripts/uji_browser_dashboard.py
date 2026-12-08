"""Uji alur unggah dashboard di browser sungguhan (Microsoft Edge tanpa jendela) dan simpan bukti.

    python scripts/uji_browser_dashboard.py

Dijalankan dengan Python yang punya ``playwright`` (bukan bagian requirements proyek). Server Streamlit
dijalankan dari ``.venv`` proyek pada port 8599 dengan ledger SEMENTARA, jadi ledger pengguna tidak
tersentuh. Data yang dipakai: ``contracts/contoh/skenario_e2e`` (data UJI).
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
BUKTI = ROOT / "reports" / "bukti_uji_browser"
URL = "http://localhost:8599"
VENV = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def metrik(page) -> dict:
    hasil = {}
    for m in page.locator('[data-testid="stMetric"]:visible').all():
        label = m.locator('[data-testid="stMetricLabel"]').inner_text().strip()
        hasil[label] = m.locator('[data-testid="stMetricValue"]').inner_text().strip()
    return hasil


def tab(page, nama: str) -> None:
    page.get_by_role("tab", name=nama).click()


def unggah(page, nama: str, terapkan: bool) -> dict:
    tab(page, "Perbarui data")
    page.locator('input[type="file"]').set_input_files(str(E2E / nama))
    expect(page.get_by_text("Ringkasan validasi (belum diterapkan)")).to_be_visible()
    page.wait_for_timeout(1500)
    ringkas = metrik(page)
    page.screenshot(path=BUKTI / f"{len(list(BUKTI.glob('*.png'))) + 1:02d}_validasi_{Path(nama).stem}.png")
    tombol = page.get_by_role("button", name="Terapkan")
    if terapkan:
        tombol.click()
        expect(page.get_by_text("diterapkan:")).to_be_visible()
    else:
        expect(page.get_by_text("File ini sudah pernah diimpor")).to_be_visible()
        expect(tombol).to_have_count(0)
    return ringkas


def foto(page, nama: str) -> None:
    page.screenshot(path=BUKTI / f"{len(list(BUKTI.glob('*.png'))) + 1:02d}_{nama}.png")


def foto_di(page, judul: str, nama: str) -> None:
    page.get_by_text(judul).evaluate("e => e.scrollIntoView({block: 'start'})")
    page.wait_for_timeout(2000)
    foto(page, nama)


def nilai(page, label: str):
    kotak = page.locator('[data-testid="stMetric"]:visible').filter(has_text=label)
    return kotak.locator('[data-testid="stMetricValue"]')


def pilih(page, judul: str, opsi: str) -> None:
    kotak = page.locator('[data-testid="stSelectbox"]:visible').filter(has_text=judul)
    kotak.locator("input").click()
    page.keyboard.type(opsi)
    page.get_by_role("option", name=opsi).click()


def tanggal_mulai(page, hari: str) -> None:
    """Ketik hari pada tanggal awal filter sidebar."""
    page.get_by_role("spinbutton", name="day, Tanggal permintaan start date").click()
    page.keyboard.type(hari)
    page.keyboard.press("Enter")


def ringkasan(page, nama_bukti: str, total: str) -> dict:
    tab(page, "Ringkasan")
    expect(page.locator('[data-testid="stMetricValue"]:visible').first).to_have_text(total)
    page.wait_for_timeout(2000)  # beri waktu grafik tergambar
    page.screenshot(path=BUKTI / f"{len(list(BUKTI.glob('*.png'))) + 1:02d}_{nama_bukti}.png")
    return metrik(page)


def jalankan(page) -> list[dict]:
    langkah = []
    page.goto(URL)
    tab(page, "Perbarui data")
    page.get_by_text("Uji / simulasi", exact=True).click()
    asal = page.get_by_label("Asal data (wajib)")
    asal.fill("skenario e2e uji browser")
    asal.press("Enter")

    langkah.append({"langkah": "validasi batch awal", "metrik": unggah(page, "01_batch_awal.csv", True)})
    page.locator('[data-testid="stSidebar"] [data-testid="stSelectbox"]').click()
    page.get_by_role("option", name="Unggahan: uji/simulasi").click()
    langkah.append({"langkah": "setelah terapkan batch awal", "metrik": ringkasan(page, "kpi_awal", "Rp350.000")})

    langkah.append({"langkah": "validasi update", "metrik": unggah(page, "02_batch_update.csv", True)})
    langkah.append({"langkah": "setelah terapkan update", "metrik": ringkasan(page, "kpi_update", "Rp460.000")})

    langkah.append({"langkah": "unggah ulang batch awal", "metrik": unggah(page, "01_batch_awal.csv", False)})
    langkah.append({"langkah": "setelah unggah ulang", "metrik": ringkasan(page, "kpi_unggah_ulang", "Rp460.000")})

    # filter tanggal: hanya 02/12 = 2.000 g x 55 = Rp110.000, lalu kembalikan ke seluruh periode
    tanggal_mulai(page, "02")
    langkah.append({"langkah": "filter tanggal 02/12", "metrik": ringkasan(page, "filter_tanggal", "Rp110.000")})
    page.get_by_role("spinbutton", name="day, Tanggal permintaan start date").press("ArrowDown")
    page.keyboard.press("Enter")
    page.get_by_role("heading").first.click()  # tutup kalender supaya nilai diterapkan
    expect(page.locator('[data-testid="stMetricValue"]:visible').first).to_have_text("Rp460.000")

    # filter satu bahan: B001 = 5.000 g x 55 + 2.000 g x 55 = Rp385.000
    page.locator('[data-testid="stSidebar"] [data-testid="stMultiSelect"]').nth(1).locator("input").click()
    page.get_by_role("option", name="Beras basmati (B001)").click()
    page.keyboard.press("Escape")
    langkah.append({"langkah": "filter bahan B001", "metrik": ringkasan(page, "filter_B001", "Rp385.000")})

    # kondisi kosong: bahan B001 digabung kategori unggas tidak punya item
    samping = page.locator('[data-testid="stSidebar"] [data-testid="stMultiSelect"]')
    samping.nth(0).locator("input").click()
    page.get_by_role("option", name="unggas").click()
    page.keyboard.press("Escape")
    expect(page.get_by_text("Tidak ada item pada filter ini").first).to_be_visible()
    foto(page, "filter_kosong")
    langkah.append({"langkah": "filter kosong (unggas + B001)", "metrik": {}})

    # batch bermasalah: hanya pratinjau, tidak diterapkan
    tab(page, "Perbarui data")
    page.locator('input[type="file"]').set_input_files(str(E2E / "03_batch_bermasalah.csv"))
    expect(nilai(page, "Ditolak")).to_have_text("5")
    page.get_by_text("Baris ditolak tidak ikut diterapkan.").scroll_into_view_if_needed()
    page.wait_for_timeout(1500)
    foto(page, "baris_ditolak")
    langkah.append({"langkah": "pratinjau batch bermasalah", "metrik": metrik(page)})

    # Keputusan Belanja pada histori simulasi (filter kosong lagi karena sumber berbeda)
    page.locator('[data-testid="stSidebar"] [data-testid="stSelectbox"]').click()
    page.get_by_role("option", name="Histori simulasi (demo)").click()
    tab(page, "Keputusan Belanja")
    expect(nilai(page, "Pengeluaran kategori")).to_have_text("Rp179.142.532")
    foto_di(page, "1. Ke mana uang paling banyak keluar?", "keputusan_daging")
    pilih(page, "Bahan yang diperiksa", "Cabai bubuk (B059)")
    expect(nilai(page, "Tidak terpenuhi penuh")).to_have_text("6 dari 22 item")
    foto_di(page, "2. Bahan apa yang paling sering tidak terpenuhi?", "keputusan_cabai")
    pilih(page, "Bahan rawan", "Saffron (B017)")
    expect(nilai(page, "Habis/terbatas, 8 minggu")).to_have_text("4 dari 16")
    foto_di(page, "3. Bahan mana yang pasokannya rawan?", "keputusan_saffron")
    langkah.append({"langkah": "keputusan belanja: daging, cabai bubuk, saffron", "metrik": metrik(page)})

    # filter sempit di tab keputusan: kategori rempah saja
    samping.nth(0).locator("input").click()
    page.get_by_role("option", name="rempah", exact=True).click()
    page.keyboard.press("Escape")
    expect(nilai(page, "Pengeluaran kategori")).not_to_have_text("Rp179.142.532")
    foto_di(page, "1. Ke mana uang paling banyak keluar?", "keputusan_filter_rempah")
    langkah.append({"langkah": "keputusan belanja: filter kategori rempah", "metrik": metrik(page)})
    return langkah


def main() -> int:
    BUKTI.mkdir(parents=True, exist_ok=True)
    for lama in BUKTI.glob("*.png"):
        lama.unlink()
    with tempfile.TemporaryDirectory() as ledger:
        server = subprocess.Popen(
            [str(VENV), "-m", "streamlit", "run", str(ROOT / "dashboard" / "app.py"), "--server.port", "8599",
             "--server.address", "localhost", "--server.headless", "true", "--browser.gatherUsageStats", "false"],
            env={**os.environ, "SULTAF_LEDGER_DIR": ledger}, cwd=ROOT,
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
                page = browser.new_page(viewport={"width": 1366, "height": 900})
                page.set_default_timeout(30000)
                expect.set_options(timeout=30000)
                try:
                    langkah = jalankan(page)
                except Exception:
                    page.screenshot(path=BUKTI / "gagal.png")
                    raise
                finally:
                    versi = browser.version
                    browser.close()
        finally:
            server.terminate()
            server.wait(timeout=20)
    hasil = {"dijalankan": dt.datetime.now().isoformat(timespec="seconds"), "browser": f"Microsoft Edge {versi} (headless)",
             "data": "UJI - contracts/contoh/skenario_e2e, bukan transaksi Sultaf", "hasil": "LULUS",
             "langkah": langkah}
    (BUKTI / "hasil.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(hasil, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
