FROM node:20-alpine AS web-build

WORKDIR /build/app
COPY app/package.json app/package-lock.json ./
RUN npm ci
COPY app/ ./
RUN npm run build


FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STEPWHERE_STATIC_DIR=/app/web

WORKDIR /app
COPY server/requirements.txt /tmp/stepwhere-requirements.txt
RUN pip install --no-cache-dir -r /tmp/stepwhere-requirements.txt

COPY server/ /app/server/
COPY eval/cases/ /app/eval/cases/
COPY --from=web-build /build/app/dist/ /app/web/

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
