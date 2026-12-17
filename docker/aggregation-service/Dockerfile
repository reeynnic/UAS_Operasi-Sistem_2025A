# Stage 1: Builder (Instalasi dependensi Python ke virtual environment terisolasi)
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY app/aggregation-service/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Stage 2: Runtime (Image akhir ramping, non-root user, tanpa secret)
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    DB_PATH=/code/data/aggregation.db

WORKDIR /code

COPY --from=builder /opt/venv /opt/venv

# Buat non-root user & siapkan direktori data SQLite dengan hak tulis milik appuser
RUN useradd --create-home --shell /bin/bash appuser && \
    mkdir -p /code/data && \
    chown -R appuser:appuser /code/data

COPY --chown=appuser:appuser app/aggregation-service/app ./app

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]