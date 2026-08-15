FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install uv
RUN pip install --no-cache-dir uv

# Copy dependency files first for Docker layer caching
COPY pyproject.toml uv.lock ./

# Install production dependencies
RUN uv sync --frozen --no-dev

# Copy application code
COPY backend ./backend

# Render provides PORT at runtime
EXPOSE 8000

CMD ["sh", "-c", "uv run --no-dev uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]