FROM python:3.12-slim AS builder

WORKDIR /app

COPY pyproject.toml .
RUN pip install --no-cache-dir -e "." 2>/dev/null || pip install --no-cache-dir \
    fastapi uvicorn pydantic pydantic-settings \
    qdrant-client elasticsearch \
    sentence-transformers transformers torch \
    openai anthropic python-multipart aiofiles \
    tiktoken pypdf python-dotenv \
    python-jose passlib bcrypt prometheus-client slowapi

FROM python:3.12-slim

RUN groupadd -r sourcelock && useradd -r -g sourcelock -d /app -s /sbin/nologin sourcelock

WORKDIR /app

COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

COPY . .

RUN mkdir -p uploads data && chown -R sourcelock:sourcelock /app

USER sourcelock

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/live')" || exit 1

CMD ["python", "main.py"]
