FROM python:3.11-slim

RUN pip install --no-cache-dir uv

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-install-project --no-cache

COPY src ./src
RUN uv sync --locked --no-cache

EXPOSE 8000
CMD ["sh", "-c", "uv run --no-sync uvicorn readout_service.api:app --host 0.0.0.0 --port ${PORT:-8000}"]