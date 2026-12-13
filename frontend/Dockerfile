# This is Dockerfile. Other file names are symbolic links.
FROM python:3.14-slim AS base

WORKDIR /app

FROM base AS development

COPY requirements-dev.txt /tmp
RUN pip install --no-cache-dir -r /tmp/requirements-dev.txt

EXPOSE 8050

CMD ["gunicorn", "app:server", "--bind", "0.0.0.0:8050", "--workers", "2"]
