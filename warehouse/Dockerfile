FROM mcr.microsoft.com/mssql/server:2025-CU8-ubuntu-24.04 AS base

# Make sqlcmd available directly
ENV PATH="/opt/mssql-tools18/bin:${PATH}"

FROM base AS development

FROM base AS production

COPY app/scripts/ /custom/scripts

USER root
RUN chmod +x /custom/scripts/*.sh

USER mssql
