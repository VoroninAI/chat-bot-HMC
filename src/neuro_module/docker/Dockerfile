# базовое окружение для nlp-системы
# с gcc, g++, torch, cuda, основными пакетами
ARG BASE_IMAGE
FROM $BASE_IMAGE

ENV CONDA_AUTO_UPDATE_CONDA=false

RUN mkdir /app
WORKDIR /app

COPY ./ /app

EXPOSE 5672
EXPOSE 5671

COPY ./docker/entrypoint.sh /app
RUN chmod +x /app/entrypoint.sh

ENTRYPOINT ["bash", "/app/entrypoint.sh"]
