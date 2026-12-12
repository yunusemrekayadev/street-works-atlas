FROM node:24-alpine AS frontend
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY index.html tsconfig.json vite.config.ts ./
COPY src ./src
COPY public ./public
RUN npm run build

FROM python:3.13-slim-bookworm AS python-base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
RUN useradd --create-home --uid 10001 atlas

FROM python-base AS verify
ENV COVERAGE_FILE=/tmp/.coverage
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-test.txt
COPY atlas ./atlas
COPY tests ./tests
USER atlas
CMD ["python", "-m", "pytest", "-q", "--cov=atlas", "--cov-report=term-missing", "--cov-fail-under=80", "-o", "cache_dir=/tmp/pytest-cache"]

FROM python-base AS runtime
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY atlas ./atlas
COPY --from=frontend /app/dist ./dist
USER atlas
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "atlas.app:app", "--host", "0.0.0.0", "--port", "8000"]
