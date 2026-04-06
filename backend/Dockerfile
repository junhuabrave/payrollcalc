FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir --upgrade pip setuptools wheel

# Install deps (cached layer before source copy)
COPY pyproject.toml .
RUN pip install --no-cache-dir ".[dev]"

# Copy source — volume-mounted in dev for hot reload
COPY . .
