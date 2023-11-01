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
from uuid import UUID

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
        
        # !!! UNCOMMENT START !!!
        # db connection
        #url = URL.create(
        #    drivername="postgresql",
        #    username="postgres",
        #    password='postgres',
        #    port='5433',
        #    host="localhost",
        #    database="postgres"
        #)
        #engine = create_engine(url)
        #self.session = sessionmaker(bind=engine)
        # !!! UNCOMMENT START !!!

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

        self.rabbitmq = RabbitMQ()

    def call_timeout(self, secnds=None) -> None:
        """Функция для установки задержки.

        Args:
            secnds (int, optional): Длительность задержки в секундах. Если указано значение None,
            то будет использовано значение по умолчанию.
        """
        
        wait_time = secnds if secnds else self.timeout
        self.log.info(f'Таймаут до следующей обработки: {wait_time} секунд')
        time.sleep(wait_time)

    def try_to_establish_rabbitmq_connect(self) -> None:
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

    from uuid import UUID

    def is_valid_uuid(self, uuid_to_test, version=4) -> bool:
        """__summary__

        Args:
            uuid_to_test (_type_): _description_
            version (int, optional): _description_. Defaults to 4.

        Returns:
            bool: _description_
        """
    
        try:
            uuid_obj = UUID(uuid_to_test, version=version)
        except ValueError:
            return False
        return str(uuid_obj) == uuid_to_test

    def validate_request(self, data: str) -> bool:
        """_summary_

        Args:
            data (str): _description_

        Returns:
            bool: _description_
        """
        
        #
        try:
            form_data = json.loads(data)
        except json.decoder.JSONDecodeError as e:
            msg = "Не удалось привести структуру запроса к формату словаря."
            return False, msg, None

        #
        required_fields = set(['ticket_id', 'request_type', 'request_data'])
        if required_fields.difference(form_data.keys()) > 0:
            msg = "Отсутсвуют обязательные поля."
            return False, msg, None
        
        #
        if not self.is_valid_uuid(form_data['ticket_id']):
            msg = "Плохое значение идентификатора запроса"
            return -1, msg, None
        
        #
        if type(form_data['request_type']) is not str:
            msg = "Неверный тип поля 'request_type' в запросе."
            return False, msg, None

        #
        if form_data['request_type'] not in self.request_types:
            msg = "Несуществующий типа запроса."
            return False, msg, None

        #
        if type(form_data['request_data']) is not dict:
            msg = "Неверный тип поля 'request_data' в запросе."
            return False, msg, None

        #
        return True, "", form_data

    def load_request(self, request: dict) -> Union[int, str, object]:
        """_summary_

        Args:
            request (dict): _description_

        Returns:
            Union[int, str, object]: _description_
        """
        
        status_code, msg, request_data = 0, "", None
        try:
            request_data = self.load_data(data=request['request_data'], 
                                          load_type=request['request_type'])
        except ValidationError:
            status_code, msg = -1, 'Ошибка в формате тела запроса'

        return status_code, msg, request_data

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

        # 
        try:
            decoded_request = body.decode('utf-8')
        except AttributeError as e:
            decoded_request = body

        #
        valid_flag, msg, form_request = self.validate_request(decoded_request)
        if not valid_flag:
            self.log.warning("Структура запроса не валидна: {msg}")
            self.rabbitmq.acknowledge(ch, method, 'nack', {'multiple': False, 'requeue': False})
            return

        #
        response = {
            'ticket_id': form_request['ticket_id'],
            'output': None,
            'ret_status': 0,
            'msg': ""
        }

        #
        status_code, msg, loaded_data = self.load_request(form_request)
        if status_code < 0:
            self.log.warning("Отправленная структура данных в запросе не валидна: {msg}")
            response['ret_status'] = -1
            response['msg'] = msg

        #
        else:
            self.log.info('Запрос валиден.')
        
            # Отправка запроса через API
            status_code, body = self.sender.send(loaded_data)

            # !!! TODO START !!!
            # ! тело запроса в Rabbitmq
            # тип запроса: enum('getDeclarant', 'checkAddress', 'addDeclarant', 'addAppeal', 'addMeteringDevicesRecord')
            # тело запроса: в соответсвии с request_data.<тип запроса>.Input
            # ...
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
            # !!! TODO END !!!
        
        # Отправка результата обработки 
        # запроса в очередь
        ret_value, msg = self.rabbitmq.set_result(json.dumps(response))
        if ret_value < 0:
            self.log.error('Не удалось записать результат в RabbitMQ-очередь: ', msg)
            raise ConnectionError
    
        # Отправка подтверждения 
        # успешной обраотки запроса в RabbitMQ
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

if __name__ == "__main__":
    pipeline = RK_Pipeline()
    pipeline.run()
