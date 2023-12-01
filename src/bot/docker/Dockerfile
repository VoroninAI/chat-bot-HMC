FROM python:3.11.6

RUN mkdir /app
WORKDIR /app
COPY . . 

COPY ./ /app

RUN chmod +x /app/docker/entrypoint.sh
RUN pip install -r /app/docker/req.txt
