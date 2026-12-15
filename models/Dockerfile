FROM python:3.12-slim

# Cegah pembuatan file .pyc dan tampilkan log secara real-time
ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1

WORKDIR /code

# Salin dan instal dependensi lebih dulu agar memanfaatkan layer caching Docker
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
  pip install --no-cache-dir -r requirements.txt

# Buat user non-root untuk keamanan saat dijalankan di container / Kubernetes
RUN useradd --create-home --shell /bin/bash appuser

# Salin source code FastAPI dan model TFLite
COPY --chown=appuser:appuser ./app ./app
COPY --chown=appuser:appuser ./models ./models

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]