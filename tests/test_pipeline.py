"""Tes ujung-ke-ujung pada workbook mentah. Butuh data/raw/dataset_sintetis_sultaf_jogja_MENTAH.xlsx."""

import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from sultaf_ds import cleaning, enrichment, kasus_uji, kpi, simulate  # noqa: E402

RAW = ROOT / "data/raw/dataset_sintetis_sultaf_jogja_MENTAH.xlsx"
RAW_SHA256 = "d4b564a006eddb3d2e445fdfb1f17ba64946d24def7373cf014b5493136df88b"


@unittest.skipUnless(RAW.exists(), "workbook mentah tidak ada")
class TestCleaning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = cleaning.file_sha256(RAW)
        cls.res = cleaning.run(RAW, ROOT / "config")
        cls.t = cls.res.tables

    def test_workbook_mentah_tidak_berubah(self):
        self.assertEqual(self.before, RAW_SHA256)
        self.assertEqual(cleaning.file_sha256(RAW), RAW_SHA256)

    def test_jumlah_baris(self):
        self.assertEqual(self.res.qa["input"]["baris_mentah_per_sheet"]["Supplier dan Penawaran"], 23339)
        self.assertEqual(len(self.t["katalog_bahan"]), 61)
        self.assertEqual(len(self.t["resep_standar"]), 20)
        self.assertEqual(len(self.t["komposisi_resep"]), 211)
        self.assertEqual(len(self.t["riwayat_penawaran"]), 23339 - 231)
        self.assertEqual(len(self.t["toko"]), 16)

    def test_riwayat_harga_tidak_hilang_saat_dedupe(self):
        r = self.t["riwayat_penawaran"]
        # T01/B001 punya 53 minggu penawaran; pengulangan id toko+bahan bukan duplikat
        self.assertEqual(len(r[(r.id_toko == "T01") & (r.id_bahan == "B001")]), 53)
        self.assertEqual(r.duplicated(["id_toko", "id_bahan", "tanggal_harga"]).sum(), 0)

    def test_harga_kosong_tidak_diisi_nol(self):
        r = self.t["riwayat_penawaran"]
        self.assertFalse((r["harga_per_satuan"] == 0).any())
        self.assertGreater(r["harga_per_satuan"].isna().sum(), 0)

    def test_konflik_satuan_resep_dikonversi(self):
        k = self.t["komposisi_resep"].set_index(["recipe_id", "id_bahan"])
        # sumber: jumlah '0.4 kg' dengan kolom satuan 'g' -> 400 g
        self.assertEqual(k.loc[("R004", "B025"), "jumlah_sumber"], "0.4 kg")
        self.assertEqual(k.loc[("R004", "B025"), "jumlah_untuk_porsi_dasar"], 400)
        self.assertIn("satuan_di_jumlah_beda_kolom", k.loc[("R004", "B025"), "flag_cleaning"])

    def test_konversi_tidak_sah_tidak_ditebak(self):
        r = self.t["riwayat_penawaran"]
        telur = r[r.id_bahan == "B047"]
        self.assertTrue(telur["harga_per_satuan_baku"].isna().all())
        self.assertTrue(telur["harga_per_satuan"].notna().any())
        self.assertTrue((self.res.review.kode_isu == "konversi_tidak_sah").any())

    def test_relasi_tidak_putus(self):
        kat = set(self.t["katalog_bahan"].id_bahan)
        self.assertTrue(self.t["komposisi_resep"].id_bahan.isin(kat).all())
        self.assertTrue(self.t["riwayat_penawaran"].id_bahan.isin(kat).all())
        self.assertTrue(self.t["riwayat_penawaran"].id_toko.isin(set(self.t["toko"].id_toko)).all())

    def test_simulasi_deterministik_dan_lengkap(self):
        args = (self.t["katalog_bahan"], self.t["resep_standar"], self.t["komposisi_resep"], self.t["riwayat_penawaran"])
        a, b = simulate.simulate(*args), simulate.simulate(*args)
        pd.testing.assert_frame_equal(a, b)
        self.assertTrue(a["is_simulasi"].all())
        self.assertTrue({"TERBELI_PENUH", "TERBELI_SEBAGIAN", "GAGAL", "PENDING"} <= set(a["status"]))
        bought = a[a["status"].isin(kpi.TERBELI)]
        self.assertTrue(bought["harga_aktual_per_satuan"].isna().any(), "harus ada kasus harga belum dicatat")
        part = a[a["status"] == "TERBELI_SEBAGIAN"]
        self.assertTrue((part["kuantitas_dibeli"] < part["kuantitas_diminta"]).all())
        self.assertTrue((part["kuantitas_dibeli"] > 0).all())
        self.assertTrue(a.loc[a["status"] == "PENDING", "kuantitas_dibeli"].isna().all())


class TestKpiManual(unittest.TestCase):
    """Satu transaksi uji yang bisa dihitung tangan (lihat README bagian 'Uji KPI manual')."""

    def test_angka_sama_dengan_hitung_tangan(self):
        items = pd.read_csv(ROOT / "tests/fixtures/transaksi_uji_manual.csv")
        r = kpi.ringkasan_pengeluaran(items)
        self.assertEqual(r["total_pengeluaran_tercatat_idr"], 5000 * 55 + 300 * 250)  # 350.000
        self.assertEqual(r["item_terbeli"], 3)
        self.assertEqual(r["item_terbeli_dengan_harga"], 2)
        self.assertEqual(r["cakupan_harga_pct"], 66.7)
        self.assertEqual(r["pct_terpenuhi_penuh"], 50.0)
        self.assertEqual(r["pct_gagal"], 25.0)

    def test_kelompok_tanpa_harga_bukan_nol(self):
        items = pd.read_csv(ROOT / "tests/fixtures/transaksi_uji_manual.csv")
        per = kpi.pengeluaran_per(items, "kategori").set_index("kategori")
        self.assertTrue(pd.isna(per.loc["unggas", "total_pengeluaran_tercatat_idr"]))
        self.assertEqual(per.loc["rempah_impor", "total_pengeluaran_tercatat_idr"], 75000)


@unittest.skipUnless(RAW.exists(), "workbook mentah tidak ada")
class TestPhase2Hardening(unittest.TestCase):
    """Rekonsiliasi, lineage, fallback harga, audit tanggal, kasus uji, enrichment (Phase 2)."""

    @classmethod
    def setUpClass(cls):
        cls.res = cleaning.run(RAW, ROOT / "config")
        cls.t = cls.res.tables

    def test_rekonsiliasi_semua_cocok(self):
        rk = self.res.rekonsiliasi
        self.assertTrue(rk["cocok"].all())
        self.assertTrue((rk["selisih"] == 0).all())
        self.assertEqual(int(rk["tidak_terlacak"].sum()), 0)

    def test_lineage_satu_status_per_baris_mentah(self):
        lin = self.res.lineage
        self.assertFalse(lin.duplicated(["sheet", "baris_excel"]).any())
        for sheet, n in self.res.qa["input"]["baris_mentah_per_sheet"].items():
            if sheet in set(lin["sheet"]):
                with self.subTest(sheet=sheet):
                    self.assertEqual(int((lin["sheet"] == sheet).sum()), n)

    def test_penawaran_terkini_fallback_tidak_mengaku_terkini(self):
        r = self.t["riwayat_penawaran"]
        pt = cleaning.penawaran_terkini(r)
        self.assertFalse(pt.duplicated(["id_toko", "id_bahan"]).any())
        last = r.sort_values("tanggal_harga").groupby(["id_toko", "id_bahan"]).tail(1).set_index(["id_toko", "id_bahan"])
        p = pt.set_index(["id_toko", "id_bahan"])
        # ketersediaan HANYA dari observasi terakhir
        pd.testing.assert_series_equal(p["ketersediaan_observasi_terakhir"].sort_index(),
                                       last.loc[p.index, "ketersediaan"].sort_index(), check_names=False)
        fb = pt[pt["is_fallback_historis"]]
        self.assertGreater(len(fb), 0)
        self.assertTrue((pd.to_datetime(fb["tanggal_harga"]) < pd.to_datetime(fb["tanggal_observasi_terakhir"])).all())
        self.assertTrue((fb["umur_harga_hari"] > 0).all())
        self.assertTrue(fb["catatan_harga"].notna().all())
        self.assertTrue(fb["status_harga"].str.startswith("FALLBACK_HISTORIS").all())
        ok = pt[pt["status_harga"] == "TERBARU_VALID"]
        self.assertTrue((ok["umur_harga_hari"] == 0).all())

    def test_audit_tanggal_ambigu(self):
        a = self.res.qa["audit_tanggal"]
        self.assertGreater(a["baris_tanggal_angka_ambigu"], 0)
        self.assertEqual(a["bacaan_alternatif_bulan_hari_jatuh_di_kalender_penawaran"], 0)
        self.assertEqual(a["tanggal_terpakai_bukan_senin"], 0)

    def test_kasus_uji_dipertahankan_dan_direkonsiliasi(self):
        k = self.t["kasus_uji_draft"]
        self.assertEqual(len(k), 304)
        rek = kasus_uji.rekonsiliasi(k, self.t["katalog_bahan"], self.t["resep_standar"], self.t["komposisi_resep"],
                                     self.t["riwayat_penawaran"])
        n = rek.groupby(["kelompok_evaluasi", "hasil"]).size().to_dict()
        self.assertEqual(n[("A_OK_RESEP", "COCOK")], 272)
        self.assertEqual(n[("A_OK_RESEP", "TIDAK_COCOK")], 1)
        self.assertEqual(n[("B_OK_BAHAN_LANGSUNG", "COCOK")], 7)
        self.assertEqual(n[("B_OK_BAHAN_LANGSUNG", "TIDAK_BISA_DIVERIFIKASI")], 1)
        self.assertEqual(n[("C_STATUS_NON_OK", "KONSISTEN")], 23)
        self.assertEqual(sum(n.values()), 304)   # tidak ada kasus yang hilang/disembunyikan

    def test_kategori_dari_enrichment_tercatat_sumbernya(self):
        kat = self.t["katalog_bahan"]
        self.assertTrue(kat["kategori"].notna().all())
        self.assertTrue(kat["sumber_kategori"].notna().all())


@unittest.skipUnless(RAW.exists(), "workbook mentah tidak ada")
class TestKonfigurasi(unittest.TestCase):
    def copy_config(self, tmp):
        dst = Path(tmp) / "config"
        shutil.copytree(ROOT / "config", dst)
        return dst

    def test_tanpa_enrichment_jalan_dan_kategori_kosong(self):
        res = cleaning.run(RAW, ROOT / "config", use_enrichment=False)
        self.assertTrue(res.tables["katalog_bahan"]["kategori"].isna().all())
        self.assertTrue(res.tables["toko"]["tipe_toko"].isna().all())
        self.assertEqual(len(res.tables["riwayat_penawaran"]), 23108)
        self.assertTrue(res.rekonsiliasi["cocok"].all())

    def test_config_hilang_berhenti_jelas(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self.copy_config(tmp)
            (cfg / "enrichment_katalog.csv").unlink()
            with self.assertRaises(enrichment.ConfigError) as ctx:
                cleaning.run(RAW, cfg)
            self.assertIn("build_enrichment_from_v1", str(ctx.exception))

    def test_konversi_belum_disetujui_diabaikan(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = self.copy_config(tmp)
            with open(cfg / "konversi_khusus.csv", "a", encoding="utf-8") as f:
                f.write("B047,kg,butir,16,,DIUSULKAN\n")
            res = cleaning.run(RAW, cfg)
            telur = res.tables["riwayat_penawaran"].query("id_bahan == 'B047'")
            self.assertTrue(telur["harga_per_satuan_baku"].isna().all())

    def test_hanya_konversi_disetujui_bersumber_yang_lolos(self):
        k = pd.DataFrame(dict(id_bahan=["B047", "B047", "B048", "B049"], dari_satuan="kg", ke_satuan="butir",
                              faktor=["16", "16", "abc", "10"], sumber=["nota 2026-12-01", "", "nota", "label"],
                              status_persetujuan=["DISETUJUI", "DISETUJUI", "DISETUJUI", "DIUSULKAN"]))
        ok, rejected = enrichment.approved_conversions(k)
        self.assertEqual(ok.index.tolist(), [0])
        self.assertEqual(len(rejected), 3)


class TestRuntimeTidakMembacaV1(unittest.TestCase):
    def test_modul_inti_tidak_merujuk_workbook_v1(self):
        pattern = re.compile(r"data/reference|reference_v1|v1\.xlsx|_v1\.xlsx", re.I)
        for mod in ["cleaning", "enrichment", "kpi", "outputs", "simulate", "validation", "kasus_uji", "dictionary"]:
            code = "\n".join(l for l in (ROOT / f"src/sultaf_ds/{mod}.py").read_text(encoding="utf-8").splitlines()
                             if "hint" not in l and "Jalankan" not in l)
            with self.subTest(modul=mod):
                self.assertIsNone(pattern.search(code))


if __name__ == "__main__":
    unittest.main()
