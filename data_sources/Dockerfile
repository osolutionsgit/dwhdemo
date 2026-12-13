# This is Dockerfile. Other file names are symbolic links.
FROM python:3.14-slim AS base

WORKDIR /app

FROM base AS production

# Install app and install requirements
COPY ./app/ /app
RUN pip install --no-cache-dir -r /app/requirements.txt

FROM base AS development

RUN groupadd --gid 1000 devel \
    && useradd --uid 1000 --gid 1000 -m devel

# Copy entrypoint script
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Install app requirements
COPY ./requirements-dev.txt /tmp
RUN pip install --no-cache-dir -r /tmp/requirements-dev.txt

# Remove requirements.txt if it exists
RUN rm -f /home/devel/requirements.txt

USER devel

RUN echo "#### Auto-generated from requirements-dev.txt: Do not edit here ####\n" > ~/requirements.txt
RUN pip freeze >> ~/requirements.txt
RUN chmod +w ~/requirements.txt

ENTRYPOINT ["/entrypoint.sh"]
