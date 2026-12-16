FROM python:3.12-slim

# Cegah pembuatan file .pyc dan tampilkan log secara real-time
ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1

WORKDIR /code

# Library sistem minimal agar opencv-python-headless berjalan aman di image python-slim
RUN apt-get update && \
  apt-get install -y --no-install-recommends libglib2.0-0 libgomp1 && \
  rm -rf /var/lib/apt/lists/*

# Salin dan instal dependensi lebih dulu agar memanfaatkan layer caching Docker
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
  pip install --no-cache-dir -r requirements.txt

# Buat user non-root untuk keamanan saat dijalankan di container / Kubernetes
RUN useradd --create-home --shell /bin/bash appuser

# Salin source code FastAPI (tanpa folder models karena murni OpenCV)
COPY --chown=appuser:appuser ./app ./app

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]