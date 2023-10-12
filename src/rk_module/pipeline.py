# dev only
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.joinpath('bot')))

import pika
import time
import json
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
from typing import Union
from pydantic import ValidationError

from request_data.get_declarant import GetDeclarant
from request_data.check_address import CheckAddress
from request_data.add_declarant import AddDeclarant
from request_data.add_appeal import AddAppeal
from request_data.add_MD_record import AddMDRecord

from utils.config import settings
from utils.rabbitmq import RabbitMQ
from utils.logger import LoggingHandler
from utils.sender import Sender

AnyInput = Union[GetDeclarant.Input, CheckAddress.Input, AddDeclarant.Input, AddAppeal.Input, AddMDRecord.Input]

class RK_Pipeline(LoggingHandler):
    def __init__(self) -> None:
        LoggingHandler.__init__(self)
        
        # db connection
        url = URL.create(
            drivername="postgresql",
            username="postgres",
            password='postgres',
            port='5433',
            host="localhost",
            database="postgres"
        )
        engine = create_engine(url)
        self.session = sessionmaker(bind=engine)

        self.link = settings.LINK
        self.request_types = [
            item.PREFIX for item in (
                GetDeclarant,
                CheckAddress,
                AddDeclarant,
                AddAppeal,
                AddMDRecord
            )
        ]

        self.sender = Sender()

        # ! stub
        #self.rabbitmq = RabbitMQ()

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
            ret_value, msg = self.rabbitmq.set_consume_queue(
                self.rabbitmq.tasks_queue.method.queue, 
                self.request_callback)
            
            if ret_value < 0:
                self.log.error(msg)
                self.call_timeout()
                continue

    def validate_and_load_request(self, data: str) -> Union[AnyInput, None]:         
        # Валидация и прогрузка типа запроса
        request_type = None
        try:
            if data['request_type'] in self.request_types:
                request_type = data['request_type']
            else:
                raise ValueError
        except ValueError:
            self.log.error('Неверный тип запроса')
        except:
            self.log.error('Неизвестная ошибка при обработке типа запроса')

        if request_type is None: return None
        
        # Валидация и прогрузка тела запроса
        request_body = None
        try:
            request_body = self.load_data(
                data=data['request_body'], load_type=request_type)
        except ValidationError:
            self.log.error('Ошибка в формате тела запроса')
        except:
            self.log.error('Неизвестная ошибка при обработке тела запроса')

        if request_body is None: return None

        return request_body

    def load_data(self, data: str, load_type: str) -> Union[GetDeclarant.Input, None]:
        match load_type:
            case GetDeclarant.PREFIX:
                request_input = GetDeclarant.Input(
                    PhoneNumber=data['PhoneNumber']
                )
            case CheckAddress.PREFIX:
                request_input = CheckAddress.Input(
                    Address=data['Address']
                )
            case AddDeclarant.PREFIX:
                request_input = AddDeclarant.Input(
                    HouseId=data['HouseId'],
                    PremiseId=data['PremiseId'],
                    IsResidential=data['IsResidential'],
                    LastName=data['LastName'],
                    FirstName=data['FirstName'],
                    MiddleName=data['MiddleName'],
                    PhoneNumber=data['PhoneNumber']
                )
            case AddAppeal.PREFIX:
                request_input = AddAppeal.Input(
                    HouseId=data['HouseId'],
                    PremiseId=data['PremiseId'],
                    IsResidential=data['IsResidential'],
                    DeclarantId=data['DeclarantId'],
                    PhoneNumber=data['PhoneNumber'],
                    Description=data['Description'],
                    AiDescription=data['AiDescription'],
                    AppealWorkGroupName=data['AppealWorkGroupName'],
                    AppealWorkName=data['AppealWorkName']
                )
            # case AddMDRecord.PREFIX:
            #     ...

        return request_input   
        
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

        # ! тело запроса в Rabbitmq
        # тип запроса: enum('getDeclarant', 'checkAddress', 'addDeclarant', 'addAppeal', 'addMeteringDevicesRecord')
        # тело запроса: в соответсвии с request_data.<тип запроса>.Input
        # ...

        # Если поля невалидны, то прекращаем исполнение данного запроса
        decoded_body = body.decode('utf-8')
        loaded_data = self.validate_and_load_request(decoded_body)
        if loaded_data is None:
            self.log.warning("Невалидная структура запроса в очереди")
            self.rabbitmq.acknowledge(ch, method, 'nack', {'multiple':False, 'requeue':False})
            return
        
        self.log.info('Структура запроса валидна.')
        
        # Отправка запроса через API
        status_code, body = self.sender.send(loaded_data)

        match status_code:
            # internal error
            case -1:
                ...
            # ok
            case 200:
                ...
            # data error
            case 400:
                ...
            # api-key error
            case 403:
                ...
            # api error
            case 500:
                ...
        
        # response = {
        #     'ticket_id': decoded_body['ticket_id'],
        #     'service': 'rk',
        #     'cmd': decoded_body['cmd'],
        #     'params': {'exit_code': 0, 'msg': ''}
        # }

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
            #self.try_to_establish_rabbitmq_connect()
            self.log.info(f'Соединение с RabbitMQ успешно установлено.')

            self.log.info(f'Ожидание запросов на обработку')

            try:
                #self.rabbitmq.channel.start_consuming()
                # ! stub
                break
            except ConnectionError as e:
                self.log.error(str(e))
                self.log.info('Закрытие соединения с RabbitMQ')
                self.rabbitmq.disconnect()
                self.call_timeout()


        

if __name__ == "__main__":
    pipeline = RK_Pipeline()
    pipeline.run()
