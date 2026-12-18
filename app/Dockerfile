FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SHELF_HOST=0.0.0.0 \
    SHELF_PORT=8000 \
    SHELF_DATA_DIR=/data

WORKDIR /app

RUN groupadd --system shelf && \
    useradd --system --gid shelf --no-create-home shelf && \
    mkdir -p /data && \
    chown shelf:shelf /data

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY shelf/ ./shelf/

USER shelf

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

CMD ["python", "-m", "shelf"]
