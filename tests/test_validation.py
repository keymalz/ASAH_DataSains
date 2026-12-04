"""Phase 2: detektor outlier, evaluasi independen, dan kebocoran data FR-09."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from sultaf_ds import cleaning as C  # noqa: E402
from sultaf_ds import outputs, validation  # noqa: E402


def series(values):
    s = pd.Series(values, dtype=float)
    return s, [s.index.to_numpy()]


class TestDetektorOutlier(unittest.TestCase):
    BASE = [100, 102, 98, 101, 99, 103, 100, 97, 102, 100]

    def flags(self, values):
        s, g = series(values)
        ratio, kind = C.outlier_ratio_dua_sisi(s, g)
        return C.is_outlier(ratio), kind

    def test_salah_ketik_nol_tertangkap(self):
        v = list(self.BASE); v[5] = 1030
        f, _ = self.flags(v)
        self.assertEqual(f.tolist(), [i == 5 for i in range(10)])

    def test_kenaikan_wajar_tidak_ditandai(self):
        v = list(self.BASE); v[5] = 150          # x1,5: di bawah ambang 2,0 (batas yang diketahui)
        f, _ = self.flags(v)
        self.assertFalse(f.any())

    def test_titik_pertama_dan_terakhir(self):
        v = list(self.BASE); v[0] = 1000; v[-1] = 10
        f, kind = self.flags(v)
        self.assertTrue(f.iloc[0] and f.iloc[-1])
        self.assertEqual(kind.iloc[-1], "tepi_akhir")   # status sementara
        self.assertEqual(kind.iloc[0], "tepi_awal")
        self.assertEqual(kind.iloc[5], "penuh")

    def test_dua_anomali_berurutan(self):
        v = list(self.BASE); v[4] = v[5] = 1000
        f, _ = self.flags(v)
        self.assertTrue(f.iloc[4] and f.iloc[5])
        self.assertEqual(int(f.sum()), 2)

    def test_harga_kosong_tidak_ditandai_dan_tidak_merusak_tetangga(self):
        v = list(self.BASE); v[3] = np.nan; v[6] = 1000
        f, _ = self.flags(v)
        self.assertFalse(f.iloc[3])
        self.assertEqual(f[f].index.tolist(), [6])

    def test_kausal_tidak_melihat_masa_depan(self):
        # mengubah nilai SETELAH titik t tidak boleh mengubah rasio kausal di t
        rng = np.random.default_rng(1)
        v = 100 + rng.normal(0, 3, 30)
        keys = ["A"] * 30
        base = outputs_ratio = C.outlier_ratio_kausal(pd.Series(v), keys)
        for t in [5, 12, 20]:
            w = v.copy(); w[t + 1:] = w[t + 1:] * 10
            r2 = C.outlier_ratio_kausal(pd.Series(w), keys)
            pd.testing.assert_series_equal(base.iloc[: t + 1], r2.iloc[: t + 1])
        self.assertTrue(np.isnan(outputs_ratio.iloc[:3]).all())   # < 3 titik riwayat -> tidak dinilai

    def test_dua_sisi_memang_melihat_masa_depan(self):
        # bukti mengapa varian dua sisi TIDAK boleh dipakai untuk fitur model
        v = np.array(self.BASE, dtype=float)
        s1, g = series(v)
        w = v.copy(); w[6:9] = 1000
        s2, _ = series(w)
        r1, _ = C.outlier_ratio_dua_sisi(s1, g)
        r2, _ = C.outlier_ratio_dua_sisi(s2, g)
        self.assertNotAlmostEqual(r1.iloc[5], r2.iloc[5])


class TestEvaluasiIndependen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = validation.evaluasi_independen(None, n_series=150)

    def test_anomali_besar_tertangkap(self):
        m = self.m[(self.m.varian.str.startswith("dua_sisi")) & (self.m.diharapkan_tertangkap == True)  # noqa: E712
                   & ~self.m.kelompok.str.startswith("posisi")]
        self.assertGreaterEqual(m["recall_pct"].min(), 95.0)

    def test_batas_detektor_dilaporkan_jujur(self):
        m = self.m[self.m.kelompok.str.contains("di_bawah_ambang") & self.m.varian.str.startswith("dua_sisi")]
        self.assertTrue((m["recall_pct"] < 10).all())   # x1,5 & x0,5 memang tidak tertangkap

    def test_alarm_palsu_rendah(self):
        fp = self.m[(self.m.kelompok == "titik bersih (alarm palsu)")]
        self.assertTrue((fp["recall_pct"] < 0.5).all())

    def test_seed_independen_berbeda_dari_seed_simulasi(self):
        from sultaf_ds import simulate
        self.assertNotEqual(validation.SEED_INDEPENDEN, simulate.SEED)


def mini_data():
    """Histori item & penawaran kecil: 2 bahan, 10 minggu (Senin 2026-01-05 s.d. Kamis 2026-03-12)."""
    rng = np.random.default_rng(7)
    items, offers = [], []
    days = pd.date_range("2026-01-05", "2026-03-12", freq="D")
    n = 0
    for d in days:
        if d.day_of_week in (0, 3):
            for b, unit in [("B001", "g"), ("B002", "ml")]:
                n += 1
                items.append(dict(request_item_id=f"I{n}", id_bahan=b, satuan_baku=unit, waktu_permintaan=d + pd.Timedelta(hours=7),
                                  kuantitas_diminta=float(rng.integers(100, 1000))))
    for w in pd.date_range("2026-01-05", "2026-03-09", freq="W-MON"):
        for toko in ["T01", "T02", "T03"]:
            for b in ["B001", "B002"]:
                p = float(100 + rng.normal(0, 2))
                offers.append(dict(id_toko=toko, id_bahan=b, tanggal_harga=w.date(), harga_per_satuan=p, harga_per_satuan_baku=p,
                                   satuan_harga="g", faktor_ke_satuan_baku=1.0, flag_outlier_harga=False))
    r = pd.DataFrame(offers).sort_values(["id_toko", "id_bahan", "tanggal_harga"]).reset_index(drop=True)
    r["flag_outlier_kausal"] = C.is_outlier(C.outlier_ratio_kausal(C.harga_banding(r), [r["id_toko"], r["id_bahan"]]))
    return pd.DataFrame(items), r


class TestKebocoranFR09(unittest.TestCase):
    def build(self, items, riwayat):
        with tempfile.TemporaryDirectory() as tmp:
            return outputs.build_fr09_dataset(items, riwayat, Path(tmp) / "x.csv")

    def test_ubah_masa_depan_tidak_mengubah_fitur_masa_lalu(self):
        items, riwayat = mini_data()
        base = self.build(items, riwayat)
        cut = pd.Timestamp("2026-02-09")
        it2 = items.copy()
        it2.loc[pd.to_datetime(it2.waktu_permintaan) >= cut, "kuantitas_diminta"] *= 50
        rw2 = riwayat.copy()
        future = pd.to_datetime(rw2.tanggal_harga) >= cut
        rw2.loc[future, ["harga_per_satuan", "harga_per_satuan_baku"]] *= 10
        rw2["flag_outlier_kausal"] = C.is_outlier(C.outlier_ratio_kausal(C.harga_banding(rw2), [rw2["id_toko"], rw2["id_bahan"]]))
        alt = self.build(it2, rw2)
        feats = ["lag_1", "lag_2", "rata2_4_minggu_sebelumnya", "harga_median_penawaran_minggu_lalu"]
        upto = base["minggu"] <= cut   # fitur minggu cut hanya boleh memakai data < cut
        pd.testing.assert_frame_equal(base.loc[upto, feats].reset_index(drop=True), alt.loc[upto, feats].reset_index(drop=True))

    def test_split_waktu_dan_minggu_tidak_lengkap(self):
        items, riwayat = mini_data()
        df = self.build(items, riwayat)
        tr, te = df[df.split == "train"], df[df.split == "test"]
        self.assertLess(tr.minggu.max(), te.minggu.min())
        # minggu terakhir (9 Mar) hanya sampai Kamis 12 Mar -> tidak lengkap, dikecualikan
        last = df[df.minggu == df.minggu.max()]
        self.assertTrue((last.split == "dikecualikan_minggu_tidak_lengkap").all())
        self.assertFalse(df.loc[df.split.isin(["train", "test"]), "minggu_lengkap"].eq(False).any())

    def test_kolom_minggu_target_bukan_fitur(self):
        self.assertNotIn("info_n_item_minggu_target", outputs.FR09_FITUR)
        self.assertNotIn(outputs.FR09_TARGET, outputs.FR09_FITUR)
        for c in outputs.FR09_BUKAN_FITUR:
            self.assertNotIn(c, outputs.FR09_FITUR)


class TestLoaderFR09(unittest.TestCase):
    """Phase 3: kolom bukan-fitur tidak bisa ikut training tanpa sengaja."""
    PATH = ROOT / "outputs/fr09/fr09_kuantitas_mingguan.csv"

    def test_kolom_terlarang_ditolak(self):
        from sultaf_ds import fr09_loader as L
        for bad in ["info_n_item_minggu_target", outputs.FR09_TARGET, "minggu_lengkap", "split", "sumber_data"]:
            with self.subTest(kolom=bad):
                with self.assertRaises(ValueError):
                    L.cek_fitur([*L.FITUR_DIIZINKAN, bad])

    @unittest.skipUnless((ROOT / "outputs/fr09/fr09_kuantitas_mingguan.csv").exists(), "jalankan run_pipeline.py dulu")
    def test_muat_split_hanya_allowlist_dan_tanpa_minggu_tidak_lengkap(self):
        from sultaf_ds import fr09_loader as L
        X, y, info = L.muat_split(self.PATH, "train")
        Xt, yt, it = L.muat_split(self.PATH, "test")
        self.assertEqual(list(X.columns), list(L.FITUR_DIIZINKAN))
        self.assertNotIn("info_n_item_minggu_target", X.columns)
        self.assertLess(info["minggu"].max(), it["minggu"].min())
        self.assertEqual(len(X) + len(Xt), 2173 + 583)
        with self.assertRaises(ValueError):
            L.muat_split(self.PATH, "dikecualikan_minggu_tidak_lengkap")


class TestKasusUjiUsulanTC027(unittest.TestCase):
    def test_asli_tetap_dan_usulan_minta_klarifikasi(self):
        asli = pd.read_csv(ROOT / "data/processed/kasus_uji_draft.csv")
        tc = asli[asli.case_id == "TC027"].iloc[0]
        self.assertEqual((tc.expected_jumlah, tc.expected_satuan, tc.expected_status), (32, "butir", "OK"))  # tidak diubah diam-diam
        rev = pd.read_csv(ROOT / "data/evaluation/kasus_uji_usulan_revisi.csv")
        r = rev[rev.case_id == "TC027-R1"].iloc[0]
        self.assertEqual(r.expected_status, "PERLU_KLARIFIKASI_SATUAN")
        self.assertEqual(r.expected_outcome_ae, "needs_clarification")
        self.assertTrue(pd.isna(r.expected_jumlah))   # tidak ada jumlah butir tebakan
        self.assertEqual(r.status_usulan, "PROPOSED")


if __name__ == "__main__":
    unittest.main()
