FROM cuda11_7:latest

ENV CONDA_AUTO_UPDATE_CONDA=false

COPY ./env.yml /tmp/env.yml

RUN conda env update -n nn_env -f /tmp/env.yml \
    && rm /tmp/env.yml \
    && conda clean -ya
