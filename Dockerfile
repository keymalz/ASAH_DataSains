# Dashboard DS (Streamlit). Data di dalam image adalah data SIMULASI.
# Dua target: "tes" (seluruh repo + dependensi terkunci, menjalankan unittest) dan "runtime" (default, minimal).

FROM python:3.12-slim AS tes
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt requirements-dashboard.txt requirements-lock.txt ./
RUN pip install --no-cache-dir -r requirements-dashboard.txt -c requirements-lock.txt
COPY . .
CMD ["python", "-m", "unittest", "discover", "-s", "tests"]

FROM python:3.12-slim AS runtime
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

COPY .streamlit .streamlit
COPY src src
COPY dashboard dashboard
COPY data/processed data/processed
COPY data/simulation data/simulation
COPY outputs/integration/ae_models.json outputs/integration/ae_models.json
COPY outputs/fr09/fr09_kuantitas_mingguan.csv outputs/fr09/fr09_kuantitas_mingguan.csv
COPY reports/forecast reports/forecast
COPY reports/qa_summary.json reports/qa_summary.json

# ledger unggahan ditaruh di volume supaya tidak hilang saat container diganti
ENV SULTAF_LEDGER_DIR=/ledger
RUN useradd --create-home app && mkdir /ledger && chown app /ledger
USER app

EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"
# config.toml mengikat ke localhost; di dalam container harus 0.0.0.0
CMD ["streamlit", "run", "dashboard/app.py", "--server.address=0.0.0.0", "--server.port=8501"]
