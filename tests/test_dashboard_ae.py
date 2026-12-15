"""Regression coverage for AE snapshot provenance and page filters."""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'dashboard'))
from halaman import ai_data
from halaman import ai_demo
from streamlit.testing.v1 import AppTest


class TestAeDashboard(unittest.TestCase):
    def test_model_demo_failure_and_public_access(self):
        with patch.dict(os.environ, {'SULTAF_MODE':'lokal', 'SULTAF_HALAMAN_AWAL':'ai'}), patch.object(ai_demo, 'call_service', side_effect=ValueError('Layanan uji tidak tersedia')):
            app = AppTest.from_file(str(ROOT / 'dashboard/app.py'), default_timeout=45).run()
            next(b for b in app.button if b.label == 'Hitung prediksi stok 7 hari').click().run()
            self.assertFalse(app.exception)
            self.assertTrue(any('Layanan uji tidak tersedia' in w.value for w in app.warning))
        with patch.dict(os.environ, {'SULTAF_MODE':'publik', 'SULTAF_HALAMAN_AWAL':'ai'}):
            app = AppTest.from_file(str(ROOT / 'dashboard/app.py'), default_timeout=45).run()
            self.assertFalse(app.exception)
            labels = {b.label for b in app.button}
            self.assertFalse(labels & {'Jalankan classifier', 'Hitung prediksi stok 7 hari', 'Buat draft demo'})

    def test_model_snapshot_contract(self):
        data = ai_data.load_bundle()
        context = data['procurement_context']
        self.assertEqual(len(context['catalog']), 61)
        self.assertEqual(len(context['recipes']), 20)
        self.assertEqual(len(context['supplier_offers']), 393)
        evaluation = data['forecast_evaluation']
        self.assertEqual(evaluation['data_label'], 'synthetic_demo')
        self.assertEqual(evaluation['materials'], 14)
        for metric in ('mae', 'rmse'):
            self.assertIn(evaluation['selected_model'], evaluation['metrics'][metric])
            for value in evaluation['metrics'][metric].values():
                self.assertGreaterEqual(value, 0)

    def test_bundle_units_and_labels(self):
        data = ai_data.load_bundle()
        self.assertEqual(len(data['reviews']), 59)
        self.assertEqual(len({(r['id_toko'], r['ref_ulasan']) for r in data['reviews']}), 52)
        ids = {s['id_toko'] for s in data['suppliers']}
        self.assertEqual(len(ids), 25)
        for row in data['reviews']:
            self.assertIn(row['id_toko'], ids)
            self.assertIn(row['prediction']['label'], ('positive', 'negative'))
            self.assertTrue(row['url_sumber'].startswith('https://'))

    def test_filters_and_empty_selection(self):
        with patch.dict(os.environ, {'SULTAF_MODE':'lokal', 'SULTAF_HALAMAN_AWAL':'ai'}):
            app = AppTest.from_file(str(ROOT / 'dashboard/app.py'), default_timeout=45).run()
            self.assertFalse(app.exception)
            self.assertEqual(next(m.value for m in app.metric if m.label == 'Anotasi terpilih'), '59')
            app.selectbox(key='ae_supplier').select('Daging Ayam Jogja').run()
            self.assertFalse(app.exception)
            self.assertEqual(next(m.value for m in app.metric if m.label == 'Anotasi terpilih'), '6')
            app.multiselect(key='ae_sentiment').set_value([]).run()
            self.assertFalse(app.exception)
            self.assertEqual(next(m.value for m in app.metric if m.label == 'Anotasi terpilih'), '0')

    def test_missing_bundle_status(self):
        with patch.dict(os.environ, {'SULTAF_MODE':'lokal', 'SULTAF_HALAMAN_AWAL':'ai'}), patch.object(ai_data, 'BUNDLE', ROOT / 'absent-ae-bundle.json'):
            app = AppTest.from_file(str(ROOT / 'dashboard/app.py'), default_timeout=45).run()
            self.assertFalse(app.exception)
            self.assertTrue(any('Paket hasil model AE belum tersedia' in w.value for w in app.warning))
