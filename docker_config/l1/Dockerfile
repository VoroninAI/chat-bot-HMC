FROM continuumio/miniconda3:23.5.2-0

ENV CONDA_AUTO_UPDATE_CONDA=false

COPY ./env.yml /tmp/env.yml

RUN conda create -n nn_env python=3.9 && \
    conda env update -n nn_env -f /tmp/env.yml \
    && rm /tmp/env.yml \
    && conda clean -ya
