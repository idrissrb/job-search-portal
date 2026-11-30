# Job Search Portal — one image for the portal (FastAPI + built React site) and the scheduler.
# Build from the repo root:  docker compose -f deploy/compose.yaml build
#
# Stage 1 (Node) compiles the React site; stage 2 (Python) runs everything. Node is not in the final image.

FROM node:24-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json frontend/.npmrc ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build


FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TZ=Africa/Tunis

# tzdata: local time (Tunis) in the logs; curl: container health check
RUN apt-get update \
 && apt-get install -y --no-install-recommends tzdata curl \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
# Same pinned versions as Fares's and Idriss's machines (CLAUDE.md "Same environment for both")
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY src/ src/
COPY --from=web /web/dist frontend/dist

# Same uid as the server user (fares = 1000): files written in the mounted data/ stay his
RUN useradd --uid 1000 --create-home app && mkdir -p data models && chown -R app:app /app
USER app

CMD ["uvicorn", "src.app.api:app", "--host", "127.0.0.1", "--port", "8000"]
