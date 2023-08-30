import pika
from pathlib import Path
from typing import Union

from classificator import Classificator
from validator import Validator
from rabbitmq import RabbitMQ
from logger import LoggingHandler

class Pipeline(LoggingHandler):
    def __init__(self):
        # logger for neuro module
        LoggingHandler.__init__(self)

        self.base_path = Path(__file__).resolve().parent

        # rabbitmq interaction
        self.rabbitmq = RabbitMQ()
        
        # NER + classification
        #self.classificator = Classificator()
        self.validator = Validator(self.base_path)

        # possible job types
        # ? поменяй если нужно
        self.job_types = {
            10: "classification+ner",
            20: "ner"
        }

    def classify_and_extract_ner(self, text: Union[str, int, float]) -> tuple[int, dict[str, str]]:
        label = 0#self.classificator.predict(text)
        entities = self.validator.extract_all_entities(text)

        return label, entities

    def extract_ner(self, text: str):
        result = self.validator.extract_bio_entities("Протекла труба по адресу Ленина 23, квартира 7.")
        return result

    def try_to_establish_rabbitmq_connect(self):
        """Функция для предпринятия множественных попыток установления соединения с сервисом RabbitMQ."""

        self.rabbitmq = RabbitMQ()
        
        ret_value = -1
        while ret_value < 0:
            # Установление соединения с RabbitMQ
            ret_value, msg = self.rabbitmq.connect()
            if ret_value < 0:
                self.log.error(msg)
                self.call_timeout()
                continue

            # Повторная инициализация используемых стрктур данных в RabbitMQ
            ret_value, msg = self.rabbitmq.prepare_rabbitmq_structure()
            if ret_value < 0:
                self.log.error(msg)
                self.call_timeout()
                continue
            
            # Задание RabbitMQ-очереди для прослушивание на наличие новых запросов
            # TODO: param for set_consume_queue
            ret_value, msg = self.rabbitmq.set_consume_queue(..., self.request_callback)
            if ret_value < 0:
                self.log.error(msg)
                self.call_timeout()
                continue

    def validate_request(self, ) -> tuple[int, str, ]:
        ret_value = 0
        msg = ''

        ...

        return ret_value, msg, 

    def request_callback(self, ch: pika.adapters.blocking_connection.BlockingChannel,
        method: pika.spec.Basic.Deliver, properties: pika.spec.BasicProperties, 
        body: bytes) -> None:
        """Функция для обработки ожидающих запросов в RabbitMQ-очереди.

        Args:
            ch (pika.adapters.blocking_connection.BlockingChannel): Связанный канал запроса.
            method (pika.spec.Basic.Deliver): Мата-данные соединения с RabbitMQ.
            properties (pika.spec.BasicProperties): Параметры запроса.
            body (bytes): Тело запроса.

        Raises:
            ConnectionError: Вызывается в случае проблем соединения с БД/RabbitMQ.
        """

        # TODO: валидация запроса
        # ? job_type может быть либо полная обработка
        # ? либо частичная (только ner)
        # ! для полной обработки: self.classify_and_extract_ner()
        # ! для частичной: self.extract_ner()
        ret_value, msg, job_type, job_body = ...

        # Если поля невалидны, то прекращаем исполнение данного запроса
        if ret_value > 0:            
            self.log.warning(msg)
            self.rabbitmq.acknowledge(ch, method, 'nack', {'multiple':False, 'requeue':False})
            return

        # TODO: сериализация запроса?
        # ? по сути, можно обойтись без структур данных по типу TrainingInputData
        # ? достаточно передать текст в виде строки и остальное сделать здесь
        # ? и не писать дополнительно код с dataclasses

        # Обработка запросов разных возможных типов
        if job_type == self.job_types[10]:
            # полная обработка
            ...

            try:
                self.log.info('Начало классификации и NER')
                result = self.classify_and_extract_ner(...)
                self.log.info('Классификация и NER успешно отработали')
            except:
                self.log.error('Произошла ошибка при классификации и/или NER')    
                # TODO: запись в rabbitmq неуспешного результата


            # TODO: запись в rabbitmq успешного результата
            ...
        elif job_type == self.job_types[20]:
            # частичная обработка
            ...

            try:
                result = self.extract_ner(...)
            except:
                ...
            
            ...

    def run(self):
        while True:
            self.try_to_establish_rabbitmq_connect()

            # Ожидание появления новых запросов в RabbitMQ-очереди на обработку
            try:
                self.rabbitmq.channel.start_consuming()
            except ConnectionError:
                #server.log.info('Закрытие соединения с RabbitMQ')
                self.rabbitmq.disconnect()
                self.call_timeout()

if __name__ == '__main__':
    pipe = Pipeline()
    print(pipe.extract_ner(''))
    #pipe.run()