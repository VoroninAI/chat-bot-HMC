import pika
import time
import json
from typing import Union
from pydantic import ValidationError
from pika.exceptions import AMQPHeartbeatTimeout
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

AnyInput = Union[
    GetDeclarant.Input, 
    CheckAddress.Input, 
    AddDeclarant.Input, 
    AddAppeal.Input, 
    AddMDRecord.Input
]

AnyType = Union[
    GetDeclarant,
    CheckAddress,
    AddDeclarant,
    AddAppeal,
    AddMDRecord
]

class RK_Pipeline:
    def __init__(self, logging_handler: LoggingHandler) -> None:
        self.log = logging_handler.log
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
            self.log.error(msg)
            return False, msg, None

        #
        required_fields = set(['ticket_id', 'request_type', 'request_data'])
        if len(required_fields.difference(form_data.keys())) > 0:
            msg = "Отсутсвуют обязательные поля."
            self.log.error(msg)
            return False, msg, None
        
        #
        if not self.is_valid_uuid(form_data['ticket_id']):
            msg = "Плохое значение идентификатора запроса"
            self.log.error(msg)
            return -1, msg, None
        
        #
        if type(form_data['request_type']) is not str:
            msg = "Неверный тип поля 'request_type' в запросе."
            self.log.error(msg)
            return False, msg, None

        #
        if form_data['request_type'] not in self.request_types:
            msg = "Несуществующий типа запроса."
            self.log.error(msg)
            return False, msg, None

        #
        if type(form_data['request_data']) is not dict:
            msg = "Неверный тип поля 'request_data' в запросе."
            self.log.error(msg)
            return False, msg, None

        #
        return True, "", form_data

    def load_request(self, request: dict) -> tuple[int, str, AnyInput, AnyType]:
        status_code, msg, request_data, cls = 0, "", None, None
        try:
            request_data, cls = self.load_data(data=request['request_data'], 
                                          load_type=request['request_type'])
        except ValidationError as e:
            # raise
            status_code, msg = -1, 'Ошибка в формате тела запроса'
            self.log.error(e)

        return status_code, msg, request_data, cls

    def load_data(self, data: dict, load_type: str) -> tuple[AnyInput, AnyType]:
        match load_type:
            case GetDeclarant.PREFIX:
                cls = GetDeclarant
                request_input = GetDeclarant.Input(**data)
            case CheckAddress.PREFIX:
                cls = CheckAddress
                request_input = CheckAddress.Input(**data)
            case AddDeclarant.PREFIX:
                cls = AddDeclarant
                request_input = AddDeclarant.Input(**data)
            case AddAppeal.PREFIX:
                cls = AddAppeal
                request_input = AddAppeal.Input(**data)
            case AddMDRecord.PREFIX:
                cls = AddMDRecord
                request_input = AddMDRecord.Input(**data)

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
            status_code, output_body, msg = self.sender.send(loaded_data, parent.PREFIX)

            # ! тело запроса в Rabbitmq
            match status_code:
                # internal error
                case Status.INTERNAL_ERROR:
                    msg = 'Возникла внутренняя ошибка модуля РК'
                    self.log.error(msg)
                # ok
                case Status.OK:
                    try:
                        response['output'] = parent.Output(**output_body).model_dump_json()
                    except ValidationError as e:
                        msg = 'Ответ от Росквартала некорректен'
                        self.log.error(msg)
                        self.log.error(str(e))
                # data error
                case Status.VALIDATION_ERROR:
                    msg = 'Переданные входные данные не прошли валидацию Росквартала'
                    self.log.error(msg)
                # api-key error
                case Status.API_KEY_ERROR:
                    msg = 'Произошла ошибка при использовании API-KEY для соединения с Роскварталом'
                    self.log.error(msg)
                # api error
                case Status.HCS_ERROR:
                    msg = 'Произошла ошибка на стороне Росквартала'
                    self.log.error(str(e))

            response['msg'] = msg
            response['ret_status'] = status_code.value

        # Отправка результата обработки 
        # запроса в очередь
        self.log.info('Отправляю ответ в rabbitmq')
        ret_value, msg = self.rabbitmq.set_result(json.dumps(response))
        if ret_value < 0:
            self.log.error('Не удалось записать результат в RabbitMQ-очередь: ', msg)
            raise ConnectionError
    
        # Отправка подтверждения 
        # успешной обраотки запроса в RabbitMQ
        self.log.info('Подтверждаю отправку в rabbitmq')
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

if __name__ == "__main__":
    handler = LoggingHandler(level=10, stdout=True)

    try:
        pipeline = RK_Pipeline(handler)
        pipeline.run()
    except Exception as e:
        raise
        handler.log.critical('Критическая ошибка при работе модуля РК')
        handler.log.critical(str(e))
