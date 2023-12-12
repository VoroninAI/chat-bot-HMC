from typing import Union
from pydantic import ValidationError
from uuid import UUID

from libs.rk.request_data.get_declarant import GetDeclarant
from libs.rk.request_data.check_address import CheckAddress
from libs.rk.request_data.add_declarant import AddDeclarant
from libs.rk.request_data.add_appeal import AddAppeal
from libs.rk.request_data.add_MD_record import AddMDRecord

from libs import logger
from libs.rk.utils.status import Status
#from libs.rk.utils.logger import LoggingHandler
from libs.rk.utils.sender import Sender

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
    def __init__(self) -> None:
        #logger = LoggingHandler(level=10, stdout=True).log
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

    def is_valid_uuid(self, uuid_to_test: str, version=4) -> bool:
        try:
            uuid_obj = UUID(uuid_to_test, version=version)
        except ValueError:
            return False
        return str(uuid_obj) == uuid_to_test

    def validate_request(self, form_data: dict) -> bool:
        required_fields = set(['ticket_id', 'request_type', 'request_data'])
        if len(required_fields.difference(form_data.keys())) > 0:
            msg = "Отсутсвуют обязательные поля."
            logger.error(msg)
            return False, msg, None
        
        #
        # if not self.is_valid_uuid(form_data['ticket_id']):
        #     msg = "Плохое значение идентификатора запроса"
        #     logger.error(msg)
        #     return -1, msg, None
        
        #
        if type(form_data['request_type']) is not str:
            msg = "Неверный тип поля 'request_type' в запросе."
            logger.error(msg)
            return False, msg, None

        #
        if form_data['request_type'] not in self.request_types:
            msg = "Несуществующий типа запроса."
            logger.error(msg)
            return False, msg, None

        #
        if type(form_data['request_data']) is not dict:
            msg = "Неверный тип поля 'request_data' в запросе."
            logger.error(msg)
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
            logger.error(e)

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
        
    def __call__(self, body: dict) -> dict | None:
        valid_flag, msg, form_request = self.validate_request(body)
        if not valid_flag:
            logger.warning(f"Структура запроса не валидна: {msg}")
            return None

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
            logger.warning(f"Отправленная структура данных в запросе не валидна: {msg}")
            response['ret_status'] = Status.INPUT_ERROR.value
            response['msg'] = msg
        #
        else:
            logger.info('Запрос валиден.')
        
            # Отправка запроса через API
            status_code, output_body, msg = self.sender.send(loaded_data, parent.PREFIX)

            match status_code:
                # internal error
                case Status.INTERNAL_ERROR:
                    # msg = 'Возникла внутренняя ошибка модуля РК'
                    logger.error(msg)
                # ok
                case Status.OK:
                    try:
                        if output_body == '':
                            response['output'] = ''
                        else:
                            response['output'] = parent.Output(**output_body).model_dump()
                    except ValidationError as e:
                        # msg = 'Ответ от Росквартала некорректен'
                        logger.error(msg)
                        logger.error(str(e))
                # data error
                # case Status.VALIDATION_ERROR:
                #     # msg = 'Переданные входные данные не прошли валидацию Росквартала'
                #     logger.error(msg)
                # # api-key error
                # case Status.API_KEY_ERROR:
                #     # msg = 'Произошла ошибка при использовании API-KEY для соединения с Роскварталом'
                #     logger.error(msg)
                # # api error
                # case Status.HCS_ERROR:
                #     # msg = 'Произошла ошибка на стороне Росквартала'
                #     logger.error(str(e))

            response['msg'] = msg
            response['ret_status'] = status_code.value

        return response
        