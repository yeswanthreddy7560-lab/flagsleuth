# Build context: repository root
FROM python:3.13-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DATABASE_URL=sqlite:////data/flagsleuth.db

WORKDIR /app

RUN adduser --disabled-password --gecos "" --uid 10001 flagsleuth \
    && mkdir -p /data \
    && chown -R flagsleuth:flagsleuth /data

COPY backend/pyproject.toml ./pyproject.toml
COPY backend/app ./app
COPY scripts ./scripts

RUN pip install --no-cache-dir .

USER flagsleuth

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
