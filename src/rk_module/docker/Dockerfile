FROM continuumio/miniconda3:23.5.2-0

ENV CONDA_AUTO_UPDATE_CONDA=false

COPY docker/env.yml /tmp/env.yml

RUN conda env update -n base -f /tmp/env.yml \
    && rm /tmp/env.yml \
    && conda clean -ya

RUN mkdir /app
WORKDIR /app

COPY ./ /app

EXPOSE 5672
EXPOSE 5671

COPY ./docker/entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

ENTRYPOINT ["bash", "/app/entrypoint.sh"]

