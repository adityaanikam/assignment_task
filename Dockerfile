# Production-ready Dockerfile for Django Credit Approval System
FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    gcc \
    libffi-dev \
    libssl-dev \
    git \
    curl \
    netcat-openbsd \
    libxml2-dev \
    libxslt1-dev \
    libjpeg-dev \
    zlib1g-dev \
    libopenblas-dev \
    liblapack-dev \
    gfortran \
    python3-dev \
    python3-pip \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m appuser

# Set workdir
WORKDIR /app

# Copy requirements first for efficient caching
COPY requirements.txt /app/
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy project files
COPY . /app/

# Ensure static, media, data, and logs directories exist and are owned by appuser and are writable
RUN mkdir -p /app/static /app/media /app/data /app/logs \
    && chown -R appuser:appuser /app/static /app/media /app/data /app/logs \
    && chmod -R 775 /app/static /app/media /app/data /app/logs \
    && chown appuser:appuser /app

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
ENV DJANGO_SETTINGS_MODULE=credit_approval.settings
ENV PORT=8000

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Healthcheck
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD curl -f http://localhost:8000/ || exit 1

# Entrypoint
ENTRYPOINT ["/app/docker-entrypoint.sh"] 