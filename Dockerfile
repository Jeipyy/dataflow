FROM python:3.13-slim-bookworm

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 FLASK_DEBUG=0
WORKDIR /app
COPY requirements.txt requirements-web.txt ./
RUN pip install --no-cache-dir -r requirements-web.txt \
    && useradd --create-home --uid 10001 dataflow \
    && install -d -m 0700 -o dataflow /tmp/dataflow-previews

COPY dataflow/ dataflow/
COPY data/sample/ data/sample/
USER dataflow
EXPOSE 8000
CMD ["gunicorn", "--bind=0.0.0.0:8000", "--workers=2", "--threads=2", "dataflow:create_app()"]
