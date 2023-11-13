FROM continuumio/miniconda3:23.5.2-0

ENV CONDA_AUTO_UPDATE_CONDA=false

COPY docker/env.yml /tmp/env.yml

RUN conda env update -n base -f /tmp/env.yml \
    && rm /tmp/env.yml \
    && conda clean -ya

WORKDIR /app

