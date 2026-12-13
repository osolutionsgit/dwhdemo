# This is Dockerfile. Other file names are symbolic links.
FROM liquibase/liquibase:5.0.4 AS base

RUN lpm add mssql --global

FROM base AS development

FROM base AS production

# Copy the changelog directory fully into the container under liquibase
COPY changelog/ /liquibase/changelog/

