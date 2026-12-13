# This is Dockerfile. Other file names are symbolic links.
FROM python:3.14-slim AS base

ENV DEBIAN_FRONTEND=noninteractive
ENV ACCEPT_EULA=Y

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    gnupg \
    apt-transport-https \
    unixodbc-dev \
    libgssapi-krb5-2 \
 && rm -rf /var/lib/apt/lists/*

RUN . /etc/os-release && \
    case "$VERSION_ID" in \
        9|10|11|12|13) ;; \
        *) echo "Debian $VERSION_ID is not currently supported." && exit 1 ;; \
    esac && \
    curl -sSL -o /tmp/packages-microsoft-prod.deb \
        https://packages.microsoft.com/config/debian/${VERSION_ID%%.*}/packages-microsoft-prod.deb && \
    dpkg -i /tmp/packages-microsoft-prod.deb && \
    rm /tmp/packages-microsoft-prod.deb

RUN apt-get update && apt-get install -y --no-install-recommends \
    msodbcsql18 \
    mssql-tools18 \
    unixodbc \
 && rm -rf /var/lib/apt/lists/*

ENV PATH="/opt/mssql-tools18/bin:${PATH}"

WORKDIR /app

FROM base AS production

# Install app and install requirements
COPY ./app/ /app
RUN pip install --no-cache-dir -r /app/requirements.txt

FROM base AS development

RUN groupadd --gid 1000 djangodev \
    && useradd --uid 1000 --gid 1000 -m djangodev

# Copy entrypoint script
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Install app requirements
COPY ./requirements-dev.txt /tmp
RUN pip install --no-cache-dir -r /tmp/requirements-dev.txt

# Remove requirements.txt if it exists
RUN rm -f /home/djangodev/requirements.txt

USER djangodev

RUN echo "#### Auto-generated from requirements-dev.txt: Do not edit here ####\n" > ~/requirements.txt
RUN pip freeze >> ~/requirements.txt
RUN chmod +w ~/requirements.txt

ENTRYPOINT ["/entrypoint.sh"]
