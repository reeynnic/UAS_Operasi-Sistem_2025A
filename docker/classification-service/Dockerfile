# Stage 1: Builder (Instalasi dependensi Python & LiteRT / TFLite runtime)
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY app/classification-service/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Stage 2: Runtime (Image akhir ramping, non-root user, tanpa secret)
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /code

COPY --from=builder /opt/venv /opt/venv

RUN useradd --create-home --shell /bin/bash appuser

COPY --chown=appuser:appuser app/classification-service/app ./app
COPY --chown=appuser:appuser app/classification-service/models/MobileNetV2.tflite ./models/MobileNetV2.tflite
COPY --chown=appuser:appuser app/classification-service/models/class_names.json ./models/class_names.json

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]