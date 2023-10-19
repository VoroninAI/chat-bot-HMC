# Устанавливаем базовый образ
FROM pytorch201_cuda
#
RUN /opt/conda/envs/nn_env/bin/python -m pip install torch sshtunnel torchvision torchaudio transformers pytorch-crf

# Ставим пакеты
RUN /opt/conda/envs/nn_env/bin/python -m pip install --use-deprecated=legacy-resolver pymorphy2 \
    pydantic>=2.0.1 pydantic-core pydantic-settings \ 
    deeppavlov pika==1.3.2 python-decouple

# 
EXPOSE 5672
EXPOSE 5671

#
RUN mkdir /nnmodule
RUN mkdir /nnmodule/src
RUN mkdir /nnmodule/nn_models
WORKDIR /nnmodule/src
COPY ./src /nnmodule/src

#
RUN /opt/conda/envs/nn_env/bin/python 

#
COPY ./entrypoint.sh /nnmodule
RUN chmod +x /nnmodule/entrypoint.sh
