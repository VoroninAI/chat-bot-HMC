# Устанавливаем базовый образ
FROM pytorch201_cuda

#
RUN mkdir /nnmodule
RUN mkdir /nnmodule/stc
RUN mkdir /nnmodule/models
WORKDIR /nnmodule
COPY ../../src /nnmodule/src

# Обновляем conda
RUN conda update -n base -c defaults conda

# Ставим пакеты
COPY ./env.yml /tmp/env.yml
RUN conda env update -n base -f /tmp/env.yml \
    && rm /tmp/env.yml \
    && conda clean -ya

# 
EXPOSE 5672
EXPOSE 5671

#
COPY ./entrypoint.sh /nnmodule
RUN chmod +x /nnmodule/entrypoint.sh

# 
ENTRYPOINT ["bash", "/nnmodule/entrypoint.sh"]

