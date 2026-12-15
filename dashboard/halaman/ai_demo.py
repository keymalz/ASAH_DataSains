"""Interactive AE model demonstrations with explicit data and evaluation provenance."""
import os

import pandas as pd
import streamlit as st

from .ai_data import call_service


def tampilkan(bundle):
    st.subheader('Model AE dan alur pengadaan')
    st.write('Model intent mengenali kebutuhan pengadaan dari teks. Prediksi stok memproyeksikan pemakaian '
             'harian, lalu menghitung sisa stok. Generator LLM menafsirkan permintaan menu dan porsi '
             'untuk menghasilkan draft dari resep serta penawaran yang disediakan.')
    st.caption('Paket DS v0.1.0 mencakup 61 bahan, 20 resep dan 393 penawaran siap pakai. '
               'Histori forecast demo AE berisi 84 hari untuk 14 bahan. Seluruh angka pengadaan ini memakai data sintetis.')
    intent_tab, forecast_tab, draft_tab = st.tabs(['Intent AE', 'Prediksi stok AE', 'Draft menu generatif'])
    enabled = os.getenv('SULTAF_MODE', 'publik') != 'publik'

    with intent_tab:
        report = bundle['reports']['intent']
        st.write('Model aktif · TF-IDF + Linear SVM berbobot kelas. Data berasal dari 578 kalimat DS '
                 'ditambah 80 kalimat sintetis AE. Empat intent bisnis dan satu kelas di luar domain.')
        st.dataframe(pd.DataFrame({'Latih':report['train_distribution'], 'Uji':report['test_distribution']}))
        st.caption('Preprocessing aktif menggunakan tokenisasi, lowercase dan TF-IDF. '
                   'Eksperimen Sastrawi dan encoder DistilBERT dibandingkan pada split yang sama. '
                   'Kelompok pola latih dan uji dipisahkan untuk mengurangi kebocoran template.')
        if enabled:
            with st.form('ae_intent_form'):
                message = st.text_area('Pertanyaan untuk classifier intent', value='Supplier daging kambing terbaik di Jogja', max_chars=1000)
                run = st.form_submit_button('Jalankan classifier')
            if run:
                try:
                    if not message.strip():
                        raise ValueError('Isi pertanyaan terlebih dahulu.')
                    result = call_service('intent/route', {'message':message.strip()})
                    if result.get('in_scope'):
                        label = result.get('intent')
                        paths = {'procurement_request':'Draft pengadaan', 'supplier_inquiry':'Supplier dan bukti sumber',
                                 'urgent_stockout':'Pemeriksaan stok mendesak', 'general_faq':'Pencarian pengetahuan RAG',
                                 'inventory_status':'Stok dari database'}
                        st.success('Intent · ' + str(label))
                        st.write('Alur tujuan · ' + paths.get(label, 'Perlu klarifikasi'))
                    else:
                        st.info('Classifier memberi hasil di luar domain. Chatbot memakai guardrail tambahan.')
                    st.json(result)
                    st.caption('Skor classifier belum dikalibrasi menjadi probabilitas. '
                               'Alur chatbot web juga memakai DeepSeek dan validasi backend.')
                except ValueError as error:
                    st.warning(str(error))

    with forecast_tab:
        evaluation = bundle['forecast_evaluation']
        st.write('Target · pemakaian per hari dan sisa stok tujuh hari dengan asumsi tanpa restock.')
        st.caption('Evaluasi berikut diekspor dari model forecast demo AE yang aktif. '
                   'Tanggal akhir histori ' + evaluation['history_end'] + '. Seluruh bahan skenario memakai gram.')
        st.dataframe(pd.DataFrame(evaluation['metrics']).rename_axis('Model').reset_index(), hide_index=True)
        st.write('Model terpilih · ' + evaluation['selected_model'])
        st.caption('Moving average dan regresi linear memakai bagian akhir histori sebagai holdout berbasis waktu. '
                   'MAE/RMSE di tabel mengukur pemakaian harian dalam gram pada skenario sintetis. '
                   'Pemilihan model masih memakai holdout yang sama sehingga hasilnya eksploratif.')
        if enabled and st.button('Hitung prediksi stok 7 hari'):
            try:
                result = call_service('stock/forecast', {'horizon_hari':7, 'limit':20})
                if result.get('data_label') != 'synthetic_demo' or not isinstance(result.get('items'), list):
                    raise ValueError('Respons prediksi demo belum sesuai.')
                st.session_state['ae_forecast_result'] = result
            except ValueError as error:
                st.session_state.pop('ae_forecast_result', None)
                st.warning(str(error))
        result = st.session_state.get('ae_forecast_result') if enabled else None
        if result:
            rows = result['items']
            if not rows:
                st.info('Belum ada bahan yang dapat diprediksi.')
            else:
                frame = pd.DataFrame(rows)
                st.dataframe(frame[['nama_bahan','satuan','stok_sekarang','proyeksi_akhir','hari_habis','rekomendasi_beli']], hide_index=True)
                name = st.selectbox('Bahan prediksi AE', frame['nama_bahan'].tolist())
                item = next(row for row in rows if row['nama_bahan'] == name)
                chart = pd.DataFrame({'Hari':range(8), 'Sisa stok': [item['stok_sekarang'], *item['proyeksi']]}).set_index('Hari')
                st.line_chart(chart)
                st.caption('Hari 0 adalah stok awal simulasi. Angka berikutnya adalah sisa pada akhir tiap hari, dalam ' + item['satuan'] + '.')

    with draft_tab:
        context = bundle['procurement_context']
        st.write('Generator cloud menafsirkan permintaan. Kuantitas dan biaya dihitung dari katalog, resep '
                 'dan penawaran paket DS, kemudian hasilnya divalidasi oleh FastAPI.')
        if enabled:
            with st.form('ae_procurement_form'):
                message = st.text_area('Permintaan menu dan porsi', value='Buat draft belanja Nasi Kebuli Kambing 30 porsi', max_chars=1000)
                run = st.form_submit_button('Buat draft demo')
            if run:
                try:
                    if not message.strip():
                        raise ValueError('Isi menu dan jumlah porsi terlebih dahulu.')
                    result = call_service('procurement/generate', {**context, 'message':message.strip()}, timeout=30)
                    st.write('Hasil · ' + str(result.get('outcome')))
                    st.write('Mode generasi · ' + str(result.get('generation_mode')))
                    if result.get('generation_mode') == 'deterministic_fallback':
                        st.info('Hasil menggunakan fallback perhitungan terstruktur. Panggilan ini belum menjadi bukti generasi cloud berhasil.')
                    catalog = {row['id_bahan']:row['nama_bahan'] for row in context['catalog']}
                    shops = {row['id_toko']:row['nama_toko'] for row in context['supplier_offers']}
                    rows = [{'Bahan':catalog.get(item['id_bahan']), 'Jumlah':item['quantity'], 'Satuan':item['unit'],
                             'Supplier':shops.get(item['id_toko']), 'Biaya simulasi Rp':item['estimated_cost_idr'],
                             'Resep sumber':item['source_recipe_id']} for item in result.get('draft_items', [])]
                    st.write(result.get('assistant_message', ''))
                    if rows:
                        st.dataframe(pd.DataFrame(rows), hide_index=True)
                        st.download_button('Unduh draft demo', pd.DataFrame(rows).to_csv(index=False),
                                           'draft_menu_ae.csv', 'text/csv')
                    if result.get('total_estimated_cost_idr') is not None:
                        st.metric('Estimasi biaya simulasi', 'Rp' + format(result['total_estimated_cost_idr'], ',.0f'))
                    st.caption('Pengajuan dan approval pembelian tersedia di aplikasi FS. Draft ini untuk evaluasi model.')
                except (ValueError, KeyError, TypeError) as error:
                    st.warning('Draft belum bisa ditampilkan. ' + str(error))
        else:
            st.info('Demo panggilan layanan tersedia pada dashboard lokal atau Manajemen.')
