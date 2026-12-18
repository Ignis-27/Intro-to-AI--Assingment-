# A5: serve /predict. Build from assignment-5/ AFTER the import has run and the model is in models/:
#   docker build -t a5-predict .
#   docker run --rm -p 8000:8000 a5-predict
# The model and the imported lots are copied into the image (A5.md Part 4): the image is self-contained
# and the model + data versions are frozen together with the code. Raw data never enters the image.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app/ app/
COPY artifacts/metadata.json artifacts/example.json artifacts/
COPY models/model.joblib models/
COPY data/clean/pluto_lots.parquet data/clean/manifest.json data/clean/

RUN useradd --create-home --uid 10001 api && chown -R api /srv
USER api

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
