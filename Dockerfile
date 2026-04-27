# ─────────────────────────────────────────────────────────────
#  CrowdWatch — Dockerfile
#  Image: kaushik21k/crowd_management:latest
# ─────────────────────────────────────────────────────────────
FROM python:3.12-slim

# System deps for OpenCV + eventlet
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies first (layer caching)
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# Copy project
COPY . .

# Environment defaults (override at runtime)
ENV FLASK_DEBUG=false \
    PORT=5000 \
    REDIS_HOST=redis \
    REDIS_PORT=6379

EXPOSE 5000

# Run with use_reloader=False (already set in run.py)
CMD ["python", "run.py"]
