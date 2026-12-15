# Optional 24/7 Cloud Container for Yearwheel (Render / Fly.io / VPS / Docker)
# Stage 1: Build React SPA
FROM node:22-slim AS frontend-build
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Lightweight Python runtime
FROM python:3.12-slim
WORKDIR /app

# Optional ffmpeg for OGG/Opus Telegram voice memo transcoding
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md LICENSE ./
COPY yearwheel/ ./yearwheel/
COPY prompts/ ./prompts/
COPY --from=frontend-build /app/yearwheel/web/dist ./yearwheel/web/dist

RUN pip install --no-cache-dir .

ENV YEARWHEEL_HOME=/data
VOLUME ["/data"]
EXPOSE 7420

CMD ["yearwheel", "start", "--host", "0.0.0.0", "--port", "7420", "--no-open"]
