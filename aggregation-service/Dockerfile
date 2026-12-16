FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1 \
  DB_PATH=/code/data/aggregation.db

WORKDIR /code

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
  pip install --no-cache-dir -r requirements.txt

# Buat user non-root & siapkan folder data SQLite dengan hak tulis milik appuser
RUN useradd --create-home --shell /bin/bash appuser && \
  mkdir -p /code/data && \
  chown -R appuser:appuser /code/data

COPY --chown=appuser:appuser ./app ./app

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]