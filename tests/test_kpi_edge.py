"""Edge case KPI (Phase 2). Semua angka harapan dihitung tangan di komentar.

Data uji dibuat di tes ini (bukan dari simulasi) supaya hitungan manual bisa diikuti.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from sultaf_ds import kpi  # noqa: E402

COLS = ["request_id", "request_item_id", "id_bahan", "nama_bahan", "kategori", "satuan_baku", "status",
        "kuantitas_diminta", "kuantitas_dibeli", "harga_aktual_per_satuan", "total_biaya_aktual", "id_toko_aktual"]


def item(i, bahan, kat, unit, status, diminta, dibeli, harga, toko):
    total = None if harga is None else harga * dibeli
    return dict(request_id="R1", request_item_id=f"R1-{i:02d}", id_bahan=bahan, nama_bahan=bahan, kategori=kat,
                satuan_baku=unit, status=status, kuantitas_diminta=diminta, kuantitas_dibeli=dibeli,
                harga_aktual_per_satuan=harga, total_biaya_aktual=total, id_toko_aktual=toko)


def frame(rows):
    return pd.DataFrame(rows, columns=COLS).astype({"kuantitas_diminta": float, "kuantitas_dibeli": float,
                                                     "harga_aktual_per_satuan": float, "total_biaya_aktual": float})


# 6 item, dihitung tangan:
#  01 daging  PENUH   1000 g  @120  T01 -> 120.000
#  02 daging  SEBAGIAN 600/1000 g @100 T02 -> 60.000
#  03 rempah  PENUH   200 g   harga kosong T01 -> tidak dihitung
#  04 rempah  GAGAL   50 g    dibeli 0
#  05 sayur   PENUH   500 g   @20   T02 -> 10.000
#  06 sayur   PENDING 300 g   dibeli kosong
MANUAL = frame([
    item(1, "B003", "daging", "g", "TERBELI_PENUH", 1000, 1000, 120, "T01"),
    item(2, "B003", "daging", "g", "TERBELI_SEBAGIAN", 1000, 600, 100, "T02"),
    item(3, "B017", "rempah", "g", "TERBELI_PENUH", 200, 200, None, "T01"),
    item(4, "B017", "rempah", "g", "GAGAL", 50, 0, None, None),
    item(5, "B030", "sayur", "g", "TERBELI_PENUH", 500, 500, 20, "T02"),
    item(6, "B030", "sayur", "g", "PENDING", 300, None, None, None),
])


class TestKpiManual2(unittest.TestCase):
    def test_ringkasan(self):
        r = kpi.ringkasan_pengeluaran(MANUAL)
        self.assertEqual(r["total_pengeluaran_tercatat_idr"], 190_000)       # 120.000 + 60.000 + 10.000
        self.assertEqual(r["item_terbeli"], 4)                               # 01,02,03,05
        self.assertEqual(r["item_terbeli_dengan_harga"], 3)
        self.assertEqual(r["cakupan_harga_pct"], 75.0)                       # 3/4
        self.assertEqual(r["item_selesai"], 5)                               # PENDING tidak dihitung
        self.assertEqual(r["pct_terpenuhi_penuh"], 60.0)                     # 3/5
        self.assertEqual(r["pct_terbeli_sebagian"], 20.0)                    # 1/5
        self.assertEqual(r["pct_gagal"], 20.0)                               # 1/5
        self.assertEqual(r["pct_tidak_terpenuhi_penuh"], 40.0)
        self.assertAlmostEqual(r["pct_terpenuhi_penuh"] + r["pct_terbeli_sebagian"] + r["pct_gagal"], 100.0, delta=0.11)

    def test_per_kategori_konsisten_dengan_total(self):
        per = kpi.pengeluaran_per(MANUAL, "kategori").set_index("kategori")
        self.assertEqual(per.loc["daging", "total_pengeluaran_tercatat_idr"], 180_000)
        self.assertTrue(np.isnan(per.loc["rempah", "total_pengeluaran_tercatat_idr"]))  # tidak diketahui, bukan 0
        self.assertEqual(per.loc["rempah", "cakupan_harga_pct"], 0.0)
        self.assertEqual(per.loc["sayur", "total_pengeluaran_tercatat_idr"], 10_000)
        self.assertEqual(per["total_pengeluaran_tercatat_idr"].sum(), kpi.ringkasan_pengeluaran(MANUAL)["total_pengeluaran_tercatat_idr"])
        self.assertEqual(per.loc["daging", "porsi_dari_total_tercatat_pct"], round(100 * 180_000 / 190_000, 1))  # 94.7

    def test_per_toko(self):
        per = kpi.pengeluaran_per(MANUAL, "id_toko_aktual").set_index("id_toko_aktual")
        self.assertEqual(per.loc["T01", "total_pengeluaran_tercatat_idr"], 120_000)   # item 03 tanpa harga dilewati
        self.assertEqual(per.loc["T01", "cakupan_harga_pct"], 50.0)                   # 1 dari 2 item T01
        self.assertEqual(per.loc["T02", "total_pengeluaran_tercatat_idr"], 70_000)
        self.assertEqual(per["item_terbeli"].sum(), 4)

    def test_pemenuhan_per_bahan_partial(self):
        p = kpi.pemenuhan_per_bahan(MANUAL).set_index("id_bahan")
        self.assertEqual(p.loc["B003", "pct_tidak_terpenuhi_penuh"], 50.0)
        self.assertEqual(p.loc["B003", "pct_kuantitas_terpenuhi"], 80.0)      # (1000+600)/(1000+1000)
        self.assertEqual(p.loc["B017", "pct_kuantitas_terpenuhi"], round(100 * 200 / 250, 1))  # 80.0
        self.assertEqual(p.loc["B030", "item_selesai"], 1)                    # PENDING tidak masuk


class TestKpiEdge(unittest.TestCase):
    def test_dataset_kosong(self):
        empty = frame([])
        r = kpi.ringkasan_pengeluaran(empty)
        self.assertIsNone(r["total_pengeluaran_tercatat_idr"])
        self.assertIsNone(r["cakupan_harga_pct"])       # 0/0 -> None, bukan error / 0
        self.assertIsNone(r["pct_gagal"])
        self.assertEqual(r["item_total"], 0)
        self.assertEqual(len(kpi.pengeluaran_per(empty, "kategori")), 0)
        self.assertEqual(len(kpi.pemenuhan_per_bahan(empty)), 0)

    def test_semua_harga_hilang(self):
        d = frame([item(1, "B001", "x", "g", "TERBELI_PENUH", 10, 10, None, "T01"),
                   item(2, "B002", "x", "g", "TERBELI_SEBAGIAN", 10, 5, None, "T01")])
        r = kpi.ringkasan_pengeluaran(d)
        self.assertIsNone(r["total_pengeluaran_tercatat_idr"])   # bukan Rp0
        self.assertEqual(r["cakupan_harga_pct"], 0.0)
        per = kpi.pengeluaran_per(d, "kategori")
        self.assertTrue(per["total_pengeluaran_tercatat_idr"].isna().all())
        self.assertTrue(per["porsi_dari_total_tercatat_pct"].isna().all())

    def test_hanya_pending_denominator_nol(self):
        d = frame([item(1, "B001", "x", "g", "PENDING", 10, None, None, None)])
        r = kpi.ringkasan_pengeluaran(d)
        self.assertEqual(r["item_selesai"], 0)
        self.assertIsNone(r["pct_terpenuhi_penuh"])
        self.assertEqual(len(kpi.pemenuhan_per_bahan(d)), 0)

    def test_kuantitas_diminta_nol_tidak_inf(self):
        d = frame([item(1, "B001", "x", "g", "GAGAL", 0, 0, None, None)])
        p = kpi.pemenuhan_per_bahan(d)
        self.assertTrue(np.isnan(p.loc[0, "pct_kuantitas_terpenuhi"]))

    def test_transaksi_ganda_ditolak(self):
        dup = pd.concat([MANUAL, MANUAL.iloc[[0]]], ignore_index=True)
        with self.assertRaisesRegex(kpi.ItemDataError, "ganda"):
            kpi.ringkasan_pengeluaran(dup)
        # setelah duplikat dibuang, angka kembali sama dengan hitungan manual
        self.assertEqual(kpi.ringkasan_pengeluaran(dup.drop_duplicates("request_item_id"))["total_pengeluaran_tercatat_idr"], 190_000)

    def test_satuan_campur_ditolak(self):
        d = frame([item(1, "B047", "unggas", "butir", "TERBELI_PENUH", 30, 30, 2000, "T01"),
                   item(2, "B047", "unggas", "g", "TERBELI_PENUH", 1000, 1000, 30, "T01")])
        with self.assertRaisesRegex(kpi.ItemDataError, "satuan campur"):
            kpi.pemenuhan_per_bahan(d)

    def test_harga_nol_ditolak(self):
        d = frame([item(1, "B001", "x", "g", "TERBELI_PENUH", 10, 10, 0, "T01")])
        with self.assertRaisesRegex(kpi.ItemDataError, "= 0"):
            kpi.ringkasan_pengeluaran(d)

    def test_status_dan_kuantitas_tidak_konsisten_ditolak(self):
        cases = {
            "status tidak dikenal": item(1, "B001", "x", "g", "SELESAI", 10, 10, 5, "T01"),
            "GAGAL harus": item(1, "B001", "x", "g", "GAGAL", 10, 3, None, None),
            "PENDING harus": item(1, "B001", "x", "g", "PENDING", 10, 0, None, None),
            "SEBAGIAN harus": item(1, "B001", "x", "g", "TERBELI_SEBAGIAN", 10, 10, 5, "T01"),
            "negatif": item(1, "B001", "x", "g", "TERBELI_PENUH", 10, -10, 5, "T01"),
        }
        for msg, row in cases.items():
            with self.subTest(msg=msg), self.assertRaises(kpi.ItemDataError):
                kpi.ringkasan_pengeluaran(frame([row]))

    def test_total_tidak_sama_harga_kali_kuantitas_ditolak(self):
        d = frame([item(1, "B001", "x", "g", "TERBELI_PENUH", 10, 10, 5, "T01")])
        d.loc[0, "total_biaya_aktual"] = 999
        with self.assertRaisesRegex(kpi.ItemDataError, "harga x kuantitas"):
            kpi.ringkasan_pengeluaran(d)

    def test_kolom_wajib(self):
        with self.assertRaisesRegex(kpi.ItemDataError, "kolom wajib"):
            kpi.ringkasan_pengeluaran(MANUAL.drop(columns="total_biaya_aktual"))


class TestKetersediaanSupplier(unittest.TestCase):
    def riwayat(self):
        # B001 minggu terakhir (2026-11-30): T01 tersedia, T02 habis, T03 status kosong.
        # minggu sebelumnya (2026-11-23): T01 terbatas, T02 tersedia, T03 kosong.
        # Observasi diketahui = 4 (2 kosong tidak dihitung), habis/terbatas = 2 -> 50.0%.
        rows = [("T01", "2026-11-30", "tersedia"), ("T02", "2026-11-30", "habis"), ("T03", "2026-11-30", None),
                ("T01", "2026-11-23", "terbatas"), ("T02", "2026-11-23", "tersedia"), ("T03", "2026-11-23", None)]
        return pd.DataFrame([dict(id_toko=t, id_bahan="B001", tanggal_harga=d, ketersediaan=k) for t, d, k in rows])

    def test_pembagi_hanya_status_diketahui(self):
        a = kpi.ketersediaan_supplier(self.riwayat()).set_index("id_bahan").loc["B001"]
        self.assertEqual(a["n_observasi"], 6)
        self.assertEqual(a["n_obs_status_diketahui"], 4)
        self.assertEqual(a["n_obs_status_tidak_diketahui"], 2)
        self.assertEqual(a["pct_obs_habis_atau_terbatas"], 50.0)   # Phase 1 akan memberi 2/6 = 33.3
        self.assertEqual(a["n_toko_tersedia_minggu_terakhir"], 1)
        self.assertEqual(a["n_toko_status_tidak_diketahui_minggu_terakhir"], 1)

    def test_semua_status_kosong(self):
        r = self.riwayat().assign(ketersediaan=None)
        a = kpi.ketersediaan_supplier(r).iloc[0]
        self.assertTrue(np.isnan(a["pct_obs_habis_atau_terbatas"]))  # tidak diketahui, bukan 0%

    def test_riwayat_kosong(self):
        self.assertEqual(len(kpi.ketersediaan_supplier(self.riwayat().iloc[0:0])), 0)


if __name__ == "__main__":
    unittest.main()
