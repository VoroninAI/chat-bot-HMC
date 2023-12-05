import requests
import json

from libs.rk.utils.logger import LoggingHandler
from libs.rk.utils.status import Status
from libs.rk.utils.config import settings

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

    def send(self, data: dict, prefix: str) -> tuple[Status, dict, str]:
        msg = ''
        try:
            response = requests.post(
                'https://beta-ads-dispatch-web.roskvartal.ru/publicApi/petrsu/chatbot/'+prefix, 
                headers=self.headers, 
                data=json.dumps(dict(data)))
            
            status_code = Status(response.status_code)
            response = response.json()
            if 'message' in response:
                msg = response['message']
        except Exception as e:

            status_code = Status.INTERNAL_ERROR
            msg = 'Внутренняя ошибка при отправке запроса в Росквартал'
            response = {}
            self.log.error(msg)
            self.log.error(str(e))
            
        return status_code, response, msg
