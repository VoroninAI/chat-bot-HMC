import requests
from typing import Union
import json

from libs.rk.request_data.get_declarant import GetDeclarant
from libs.rk.request_data.check_address import CheckAddress
from libs.rk.request_data.add_declarant import AddDeclarant
from libs.rk.request_data.add_appeal import AddAppeal
from libs.rk.request_data.add_MD_record import AddMDRecord

from libs.rk.utils.logger import LoggingHandler
from libs.rk.utils.status import Status
from libs.rk.utils.config import settings

AnyInput = Union[
    GetDeclarant.Input, 
    CheckAddress.Input, 
    AddDeclarant.Input, 
    AddAppeal.Input, 
    AddMDRecord.Input
]
# from logger import LoggingHandler
# from status import Status
# from config import settings

class Sender(LoggingHandler):
    def __init__(self) -> None:
        LoggingHandler.__init__(self)
        self.url = settings.API_URL
        self.api_key = settings.API_KEY
        self.headers = {
            "X-Api-Key": '8EBF24CC-2B92-4F33-A21C-ACA13EA2928E',
            "Content-Type": "application/json"
        }

    def send(self, data: AnyInput, prefix: str) -> tuple[Status, dict, str]:
        msg = ''
        try:
            flag = type(data) is AddMDRecord.Input
            if flag:
                data=data.model_dump_json()
            else:
                data=json.dumps(dict(data))
            response = requests.post(
                'https://beta-ads-dispatch-web.roskvartal.ru/publicApi/petrsu/chatbot/'+prefix, 
                headers=self.headers, 
                data=data)
            
            if flag:
                status_code = Status.OK
                # print(response)
                response = ''
                msg = ''
            else:
                status_code = Status(response.status_code)
                response = response.json()
                # print(response)
                if 'message' in response:
                    msg = response['message']
        except Exception as e:
            raise

            status_code = Status.INTERNAL_ERROR
            msg = 'Внутренняя ошибка при отправке запроса в Росквартал'
            response = {}
            self.log.error(msg)
            self.log.error(str(e))
            
        return status_code, response, msg
