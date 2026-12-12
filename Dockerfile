# Dashboard DS (Streamlit). Data di dalam image adalah data SIMULASI.
FROM python:3.12-slim

WORKDIR /app
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

COPY .streamlit .streamlit
COPY src src
COPY dashboard dashboard
COPY data/processed data/processed
COPY data/simulation data/simulation
COPY outputs/fr09/fr09_kuantitas_mingguan.csv outputs/fr09/fr09_kuantitas_mingguan.csv
COPY reports/forecast reports/forecast
COPY reports/qa_summary.json reports/qa_summary.json

# ledger unggahan ditaruh di volume supaya tidak hilang saat container diganti
ENV SULTAF_LEDGER_DIR=/ledger
RUN useradd --create-home app && mkdir /ledger && chown app /ledger
USER app

EXPOSE 8501
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"
# config.toml mengikat ke localhost; di dalam container harus 0.0.0.0
CMD ["streamlit", "run", "dashboard/app.py", "--server.address=0.0.0.0", "--server.port=8501"]
