FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATABASE_PATH=/storage/aegis.sqlite
WORKDIR /project/backend
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt && useradd -u 10001 -M aegis && mkdir /storage && chown aegis /storage
COPY app app
COPY migrations migrations
COPY alembic.ini .
USER 10001
HEALTHCHECK --interval=10s --timeout=5s --start-period=15s CMD ["python","-c","import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/v1/ready',timeout=4)"]
CMD ["sh","-c","alembic upgrade head && exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 --no-access-log"]
