import pika
import time
import json
from typing import Union
from pydantic import ValidationError
from uuid import UUID

from request_data.get_declarant import GetDeclarant
from request_data.check_address import CheckAddress
from request_data.add_declarant import AddDeclarant
from request_data.add_appeal import AddAppeal
from request_data.add_MD_record import AddMDRecord

from utils.status import Status
from utils.rabbitmq import RabbitMQ
from utils.logger import LoggingHandler
from utils.sender import Sender

AnyInput = Union[GetDeclarant.Input, CheckAddress.Input, AddDeclarant.Input, AddAppeal.Input, AddMDRecord.Input]

class RK_Pipeline(LoggingHandler):
    def __init__(self) -> None:
        LoggingHandler.__init__(self)
        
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

    def is_valid_uuid(self, uuid_to_test: str, version=4) -> bool:
        try:
            uuid_obj = UUID(uuid_to_test, version=version)
        except ValueError:
            return False
        return str(uuid_obj) == uuid_to_test

    def validate_request(self, data: str) -> bool:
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

    def load_request(self, request: dict) -> tuple[int, str, object, object]:
        status_code, msg, request_data, cls = 0, "", None, None
        try:
            request_data, cls = self.load_data(data=request['request_data'], 
                                          load_type=request['request_type'])
        except ValidationError:
            status_code, msg = -1, 'Ошибка в формате тела запроса'

        return status_code, msg, request_data, cls

    def load_data(self, data: str, load_type: str) -> tuple[Union[GetDeclarant.Input, None], object]:
        match load_type:
            case GetDeclarant.PREFIX:
                cls = GetDeclarant
                request_input = GetDeclarant.Input(
                    PhoneNumber=data['PhoneNumber']
                )
            case CheckAddress.PREFIX:
                cls = CheckAddress
                request_input = CheckAddress.Input(
                    Address=data['Address']
                )
            case AddDeclarant.PREFIX:
                cls = AddDeclarant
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
                cls = AddAppeal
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

        return request_input, cls
        
    def request_callback(self, ch: pika.adapters.blocking_connection.BlockingChannel,
        method: pika.spec.Basic.Deliver, properties: pika.spec.BasicProperties, 
        body: bytes) -> None:
        """Функция для обработки ожидающих запросов в RabbitMQ-очереди.

        Args:
            ch (pika.adapters.blocking_connection.BlockingChannel): Связанный канал запроса.
            method (pika.spec.Basic.Deliver): Мета-данные соединения с RabbitMQ.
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
            self.log.warning(f"Структура запроса не валидна: {msg}")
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
        status_code, msg, loaded_data, parent = self.load_request(form_request)
        if status_code < 0:
            self.log.warning(f"Отправленная структура данных в запросе не валидна: {msg}")
            response['ret_status'] = Status.INPUT_ERROR.value
            response['msg'] = msg
        #
        else:
            self.log.info('Запрос валиден.')
        
            # Отправка запроса через API
            status_code, output_body, msg = self.sender.send(loaded_data, loaded_data['request_type'])

            # ! тело запроса в Rabbitmq
            match status_code:
                # internal error
                case Status.INTERNAL_ERROR:
                    ...
                # ok
                case Status.OK:
                    ser_output = parent.Output(**output_body)
                # data error
                case Status.VALIDATION_ERROR:
                    ...
                # api-key error
                case Status.API_KEY_ERROR:
                    ...
                # api error
                case Status.HCS_ERROR:
                    ...

            response['msg'] = msg
            response['ret_status'] = status_code.value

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
    sender = Sender()
    # pipeline = RK_Pipeline()
    # pipeline.run()
    parent = CheckAddress
    data = {'Address': 'г. Курск, ул Дейнеки, д. 9, кв. 22'}
    prefix = 'checkAddress'

    # Отправка запроса через API
    status_code, output_body, msg = sender.send(data, prefix)
    
    ser_output = ''
    # ! тело запроса в Rabbitmq
    match status_code:
        # internal error
        case Status.INTERNAL_ERROR:
            # ! log error
            ...
        # ok
        case Status.OK:
            ser_output = parent.Output(**output_body).model_dump()
        # data error
        case Status.VALIDATION_ERROR:
            ...
        # api-key error
        case Status.API_KEY_ERROR:
            ...
        # api error
        case Status.HCS_ERROR:
            ...

    response = {
        'ticket_id': '1',
        'output': ser_output,
        'ret_status': 0,
        'msg': ""
    }

    response['msg'] = msg
    response['ret_status'] = status_code.value

    print(response)
