Сборка нейросетевого модуля (из директории /chatbot/src/neuro_module/):

`docker build . -f docker/Dockerfile -t nn_module --build-arg <BASE_IMAGE>`

<BASE_IMAGE> - ссылка на контейнер-прослойку с окружением

Запуск нейросетевого модуля:
1. Отдельно
`docker run --gpus all --privileged --name=chatbot-nn -v ... --env-file .env -p 5672:5672 -p 5671:5671`
2. Вместе со всей системой (docker-compose)
`TODO`

