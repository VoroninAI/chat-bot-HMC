FROM python:latest
WORKDIR /app
COPY . . 

COPY ./docker/requirements.txt /tmp/requirements.txt

RUN pip install -r /tmp/requirements.txt
