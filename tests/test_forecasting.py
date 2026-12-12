"""Uji forecasting: reproduksi hasil Fariz, tanpa kebocoran, pemilihan metode, dan kasus tepi."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from sultaf_ds import forecasting as F  # noqa: E402

DATA = ROOT / "outputs" / "fr09" / "fr09_kuantitas_mingguan.csv"
FARIZ = ROOT / "handoff" / "paket_fariz_fr09" / "hasil_eksperimen"
_CACHE: dict = {}


def hasil() -> dict:
    if "h" not in _CACHE:
        _CACHE["h"] = F.evaluasi(DATA)
    return _CACHE["h"]


class TestReproduksiFariz(unittest.TestCase):
    def test_metrik_test_lr_dan_dt_sama_dengan_hasil_fariz(self):
        ref = pd.read_csv(FARIZ / "metrik_model_test.csv")
        pakai = {"Linear Regression": "linear_regression", "Decision Tree Regressor": "decision_tree"}
        mine = hasil()["metrik_test"]
        for _, r in ref.iterrows():
            m = mine[(mine["prediktor"] == pakai[r["model"]]) & (mine["satuan_baku"] == r["satuan_baku"])].iloc[0]
            # toleransi 0,01: LR dengan one-hot pada 11 baris (butir/lembar) berbeda ~0,001 antar-BLAS
            self.assertAlmostEqual(m["MAE"], r["MAE"], delta=0.01, msg=(r["model"], r["satuan_baku"]))
            self.assertAlmostEqual(m["RMSE"], r["RMSE"], delta=0.01)
            self.assertEqual(int(m["n"]), int(r["n"]))

    def test_baseline_sama_dengan_baseline_test(self):
        ref = pd.read_csv(ROOT / "outputs" / "fr09" / "baseline_test.csv")
        pakai = {"naif_minggu_lalu": "naif_minggu_lalu", "rata2_4_minggu": "rata2_4_minggu"}
        mine = hasil()["metrik_test"]
        for _, r in ref.iterrows():
            m = mine[(mine["prediktor"] == pakai[r["baseline"]]) & (mine["satuan_baku"] == r["satuan_baku"])].iloc[0]
            self.assertAlmostEqual(m["MAE"], r["MAE"], delta=0.06)
            self.assertAlmostEqual(m["RMSE"], r["RMSE"], delta=0.06)


class TestTanpaKebocoran(unittest.TestCase):
    def test_split_kronologis_dan_jendela_sebelum_test(self):
        d = F.muat_dataset(DATA)
        self.assertLess(d["train"]["minggu"].max(), d["test"]["minggu"].min())
        j = hasil()["jendela"]
        self.assertEqual(len(j), 3)
        self.assertLess(pd.Timestamp(j[0][1]), pd.Timestamp(j[1][0]))
        self.assertLess(pd.Timestamp(j[1][1]), pd.Timestamp(j[2][0]))
        self.assertLess(pd.Timestamp(j[2][1]), d["test"]["minggu"].min())

    def test_mengubah_target_test_tidak_mengubah_pemilihan_metode(self):
        """Pemilihan metode dan hiperparameter hanya boleh bergantung pada train."""
        df = pd.read_csv(DATA)
        df.loc[df["split"] == "test", "target_kuantitas_diminta"] *= 10
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "ubah.csv"
            df.to_csv(p, index=False)
            h2 = F.evaluasi(p)
        h1 = hasil()
        self.assertEqual(h1["metode_terpilih"], h2["metode_terpilih"])
        self.assertEqual(h1["params_dt"], h2["params_dt"])
        pd.testing.assert_frame_equal(h1["validasi_bergulir"], h2["validasi_bergulir"])

    def test_fitur_hanya_dari_allowlist(self):
        from sultaf_ds.fr09_loader import FITUR_DIIZINKAN
        self.assertTrue(set(F.NUMERIK) | {"id_bahan"} <= set(FITUR_DIIZINKAN))

    def test_prediksi_tidak_negatif(self):
        p = hasil()["prediksi_test"]
        for k in ["linear_regression", "linear_regression_tanpa_harga", "decision_tree"]:
            self.assertGreaterEqual(p[k].min(), 0.0)


class TestPemilihan(unittest.TestCase):
    def test_terpilih_adalah_rata_validasi_terendah(self):
        h = hasil()
        self.assertEqual(h["metode_terpilih"], h["rata_validasi"].idxmin())

    def test_metrik_regresi_bukan_klasifikasi(self):
        self.assertEqual(set(hasil()["metrik_test"].columns), {"prediktor", "satuan_baku", "n", "MAE", "RMSE", "rata2_target"})

    def test_hasil_tersimpan_sama_dengan_hitung_ulang(self):
        simpan = json.loads((ROOT / "reports" / "forecast" / "pemilihan_metode.json").read_text("utf-8"))
        self.assertEqual(simpan["metode_terpilih_validasi"], hasil()["metode_terpilih"])
        self.assertFalse(simpan["model_ml_terpasang"])
        for k, v in simpan["rata_validasi"].items():
            # Pembanding sederhana dan pohon keputusan deterministik: sama sampai pembulatan simpanan (6 desimal). Regresi linear bergantung pada pustaka aljabar linear
            # (Windows vs Linux CI selisih ~3e-5), jadi diberi toleransi kecil yang tetap jauh di bawah selisih antarmetode.
            if k in ("naif_minggu_lalu", "rata2_4_minggu", "decision_tree"):
                self.assertAlmostEqual(v, float(hasil()["rata_validasi"][k]), places=5, msg=k)
            else:
                self.assertAlmostEqual(v, float(hasil()["rata_validasi"][k]), delta=1e-3, msg=k)

    def test_metode_produksi_hanya_yang_tanpa_artefak(self):
        self.assertEqual(F.metode_produksi({"metode_terpilih": "decision_tree"}), "rata2_4_minggu")
        self.assertEqual(F.metode_produksi({"metode_terpilih": "naif_minggu_lalu"}), "naif_minggu_lalu")


class TestKasusTepi(unittest.TestCase):
    def setUp(self):
        self.katalog = pd.read_csv(ROOT / "data" / "processed" / "katalog_bahan.csv")

    def _tulis(self, df: pd.DataFrame) -> Path:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        p = Path(self._tmp.name) / "d.csv"
        df.to_csv(p, index=False)
        return p

    def test_bahan_tanpa_riwayat_tidak_diprediksi(self):
        t = F.prediksi_mingguan(DATA, self.katalog)
        tanpa = t[t["status"] == F.STATUS_TANPA_RIWAYAT]
        self.assertGreaterEqual(len(tanpa), 1)
        self.assertTrue(tanpa["estimasi_kuantitas"].isna().all())
        self.assertIn("B020", set(tanpa["id_bahan"]))   # Za'atar: ada di katalog, tidak pernah diminta

    def test_kurang_dari_4_minggu_tidak_diprediksi_dan_bukan_nol(self):
        d = pd.read_csv(DATA)
        minggu = sorted(d["minggu"].unique())
        d = d[~((d["id_bahan"] == "B001") & (d["minggu"] == minggu[-2]))]   # satu minggu hilang
        t = F.prediksi_mingguan(self._tulis(d), self.katalog).set_index("id_bahan")
        self.assertEqual(t.loc["B001", "status"], F.STATUS_KURANG)
        self.assertTrue(pd.isna(t.loc["B001", "estimasi_kuantitas"]))

    def test_permintaan_nol_tetap_diprediksi_nol(self):
        d = pd.read_csv(DATA)
        d.loc[(d["id_bahan"] == "B001") & (d["minggu_lengkap"]), "target_kuantitas_diminta"] = 0.0
        t = F.prediksi_mingguan(self._tulis(d), self.katalog).set_index("id_bahan")
        self.assertEqual((t.loc["B001", "status"], t.loc["B001", "estimasi_kuantitas"]), (F.STATUS_OK, 0.0))

    def test_metode_tidak_dikenal_ditolak(self):
        with self.assertRaises(ValueError):
            F.prediksi_mingguan(DATA, self.katalog, "decision_tree")

    def test_data_terlalu_pendek_untuk_validasi_ditolak(self):
        d = F.muat_dataset(DATA)["train"]
        d = d[d["minggu"] < d["minggu"].sort_values().unique()[10]]
        with self.assertRaises(ValueError):
            F.jendela_validasi(d)


if __name__ == "__main__":
    unittest.main()
