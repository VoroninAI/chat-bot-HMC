# Устанавливаем базовый образ
FROM pytorch201_cuda

#
RUN mkdir /nnmodule
RUN mkdir /nnmodule/src
RUN mkdir /nnmodule/nn_models
WORKDIR /nnmodule/src
COPY ./src /nnmodule/src

RUN apt install python3.9
RUN python3.9 --version

#
RUN apt-get update
RUN apt-get upgrade -y
RUN apt-get install -y python3-pip

# Ставим пакеты
RUN python3.9 -m pip install --use-deprecated=legacy-resolver pymorphy2 \
    pydantic>=2.0.1 pydantic-core pydantic-settings \ 
    deeppavlov pika==1.3.2 python-decouple sshtunnel

# 
EXPOSE 5672
EXPOSE 5671

#
COPY ./entrypoint.sh /nnmodule
RUN chmod +x /nnmodule/entrypoint.sh

ENTRYPOINT ["bash", "/nnmodule/entrypoint.sh"]
#CMD [ "tail", "-f", "/dev/null" ]
