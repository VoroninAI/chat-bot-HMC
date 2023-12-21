import pika
from pathlib import Path
from typing import Union
from pika.exceptions import AMQPHeartbeatTimeout
import json
import time

from classificator import Classificator, BertClassifier
from validator import Validator
from rabbitmq import RabbitMQ
from logger import LoggingHandler

# дублирование класса для загрузки моделей (костыль)
import __main__
setattr(__main__, "BertClassifier", BertClassifier)

class Pipeline(LoggingHandler):
    def __init__(self):
        # logger for neuro module
        LoggingHandler.__init__(self)

        # Выставление таймаута для получения нового 
        # запроса после окончания обработки текущего
        self.timeout = 3

        # rabbitmq interaction
        self.rabbitmq = RabbitMQ()
        # self.try_to_establish_rabbitmq_connect()
        
        # NER + classification
        self.classificator = Classificator()
        print("Classificator ready!")

        self.validator = Validator()
        print("Validator ready!")

        # possible cmds
        self.req_cmds = {
            "cls": {'text': lambda v: type(v) is str},
            "ner": {'text': lambda v: type(v) is str}
        }

    def classify(self, text: Union[str, int, float]) -> int:
        label = self.classificator.predict(text)
        return label
    
    def extract_ner(self, text: str):
        # DATA EXAMPLE: "Протекла труба по адресу Ленина 23, квартира 7."
        result = self.validator.extract_all_entities(text).data
        return result

    def call_timeout(self, secnds=None) -> None:
        """Функция для установки задержки.

        Args:
            secnds (int, optional): Длительность задержки в секундах. Если указано значение None,
            то будет использовано значение по умолчанию.
        """
        
        wait_time = secnds if secnds else self.timeout
        self.log.info(f'Таймаут до следующей обработки: {wait_time} секунд')
        time.sleep(wait_time)


    def try_to_establish_rabbitmq_connect(self):
        """Функция для предпринятия множественных попыток 
        установления соединения с сервисом RabbitMQ."""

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
            ret_value, msg = self.rabbitmq.set_consume_queue(self.rabbitmq.tasks_queue.method.queue, 
                                                             self.request_callback)
            if ret_value < 0:
                self.log.error(msg)
                self.call_timeout()
                continue
    
    def validate_request(self, data: str) -> bool: 
        """Валидация полученной структуры данных
          из rabbitmq-очереди.

        Args:
            data (str): сырая структура данных. 

        Returns:
            bool: True - структура данных data валидана 
            (может быть обработана), иначе False.
        """
        
        #
        formated_data = None
        expect_fields = {'ticket_id', 'cmd', 'params'}

        # Проверка 1 (подходящая структура данных)
        try:
            formated_data = json.loads(data)
            if type(formated_data) is not dict:
                raise TypeError
        except (json.JSONDecodeError, TypeError) as e:
            return False

        # Проверка 2 (присутствие нужных полей в запросе)
        data_fields = set(formated_data.keys())
        if len(expect_fields.difference(data_fields)):
            return False

        # Проверка 3 (указана обробатываемая команда)
        if formated_data['cmd'] not in self.req_cmds.keys():
            return False
        
        # Проверка 4 (для команды указаны необходимые параметры)
        cmd_params = set(formated_data['params'].keys())
        expect_params = set(self.req_cmds[formated_data['cmd']].keys())
        if len(expect_params.difference(cmd_params)):
            return False

        return True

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

        self.log.info('Получен новый запрос из очереди.')

        # Если поля невалидны, то прекращаем исполнение данного запроса
        if not self.validate_request(body.decode('utf-8')):
            self.log.warning("Невалидная структура запроса в очереди")
            self.rabbitmq.acknowledge(ch, method, 'nack', {'multiple':False, 'requeue':False})
            return
        else:
            self.log.info('Структура запроса валидна.')
        
        #
        job_data = json.loads(body.decode('utf-8'))
        ret_value, msg = 0, ""
        result, result_field = None, None
        
        response = {
            'ticket_id': job_data['ticket_id'],
            'service': 'nn',
            'cmd': job_data['cmd'],
            'params': {'exit_code': 0,'msg': ''}
        }

        # Обработка команды на определения 
        # класса текста
        if job_data['cmd'] == 'cls':
            
            self.log.info('Распознана команда на классификацию текста')
            result_field = "class"

            self.log.info('Старт исполнения команды.')

            try:
                result = self.classify(job_data['params']['text'])
            except (Exception) as e:
                ret_value, msg = -1, str(e)
   
            self.log.info('Завершение исполнения команды.')

        # Обработка команды на извлечение 
        # именованных сущностей из текста
        elif job_data['cmd'] == 'ner':
            
            self.log.info('Распознана команда на извлечение именованных сущностей из текста')
            result_field = "features"

            self.log.info('Старт исполнения команды.')

            try:
                result = self.extract_ner(job_data['params']['text'])
            except (Exception) as e:
                ret_value, msg = -1, str(msg)
            
            self.log.info('Завершение исполнения команды.')

        # Формирование структуры
        # с результатми обработки запроса
        if ret_value < 0:
            self.log.error('Произошла ошибка: ', msg)
            response['params']['exit_code'] = -1
            response['params']['msg'] = msg
        else:
            self.log.info('Команда исполнена успещно.')
            response['params'][result_field] = result
                
        # Отправка результата обработки 
        # запроса в очередь
        ret_value, msg = self.rabbitmq.set_result(json.dumps(response))
        if ret_value < 0:
            self.log.error('Не удалось записать результат в RabbitMQ-очередь: ', msg)
            raise ConnectionError
    
        #
        ret_value, msg = self.rabbitmq.acknowledge(ch, method, 'ack')
        if ret_value < 0:
            self.log.error('Не удалось отправить ack в RabbitMQ-очередь: ', msg)
            raise ConnectionError


    def run(self):
        while True:
            self.log.info(f'Попытки установления соединения с RabbitMQ.')
            self.try_to_establish_rabbitmq_connect()
            self.log.info(f'Соединение с RabbitMQ успешно установлено.')

            self.log.info(f'Ожидание запросов на обработку')

            try:
                self.rabbitmq.channel.start_consuming()
            except ConnectionError as e:
                self.log.error(str(e))
                self.log.info('Закрытие соединения с RabbitMQ')
                self.rabbitmq.disconnect()
                self.call_timeout()
            except AMQPHeartbeatTimeout as e:
                self.log.error(str(e))
                self.log.info('Закрытие соединения с RabbitMQ')
                self.rabbitmq.disconnect()
                self.call_timeout()

if __name__ == '__main__':
    pipe = Pipeline()
    #print(pipe.extract_ner(''))
    pipe.run()
