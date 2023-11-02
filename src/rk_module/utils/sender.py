import requests
import json

from utils.logger import LoggingHandler
from utils.status import Status
from utils.config import settings

class Sender(LoggingHandler):
    def __init__(self) -> None:
        LoggingHandler.__init__(self)
        self.url = settings.API_URL
        self.api_key = settings.API_KEY
        self.headers = {
            "X-Api-Key": '8EBF24CC-2B92-4F33-A21C-ACA13EA2928E',
            "Content-Type": "application/json"
        }

    def send(self, data: dict, prefix: str) -> tuple[Status, dict, str]:
        msg = ''
        try:
            response = requests.post('https://beta-ads-dispatch-web.roskvartal.ru/publicApi/petrsu/chatbot/'+prefix, headers=self.headers, data=json.dumps(data))
            print(response)
            status_code = Status(response.status_code)
            response = response.json()
        except Exception as e:
            status_code = Status.INTERNAL_ERROR
            msg = 'Внутренняя ошибка при отправке запроса в Росквартал'
            response = {}
            self.log.error(msg)
            self.log.error(str(e))
            
        return status_code, response, msg

# a = Sender()
# print(a.send(data={'Address': 'г. Курск, ул Дейнеки, д. 9, кв. 22'}, prefix='checkAddress'))
# print(a.send(data={'PhoneNumber': '89006000606'}, prefix='getDeclarant'))