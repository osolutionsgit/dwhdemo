# This is Dockerfile. Other file names are symbolic links
FROM apache/airflow:3.3.1-python3.13 AS base

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

FROM base AS development

FROM base AS production

###############
###### dags and plugins cannot be baked into the image, because /opt/airflow is usually a mounted volume
###############
# # Copy directories
# COPY ./app/plugins/ /opt/airflow/plugins/
# COPY ./app/dags/ /opt/airflow/dags/
