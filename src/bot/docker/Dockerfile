FROM python:latest
WORKDIR /app

COPY ./docker/requirements.txt /tmp/equirements.txt

EXPOSE 5672
EXPOSE 5671

RUN pip install -r /tmp/equirements.txt