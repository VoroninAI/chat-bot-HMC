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
            "X-Api-Key": self.api_key,
            "Content-Type": "application/json"
        }

    def send(self, data: dict) -> tuple[Status, dict, str]:
        try:
            response = requests.post(self.url, headers=self.headers, data=json.dumps(data)).json()
            status_code = Status(response.status_code)
        except Exception as e:
            status_code = Status.INTERNAL_ERROR
            msg = 'Внутренняя ошибка при отправке запроса в Росквартал'
            response = {}
            self.log.error(msg)
            self.log.error(str(e))
            
        return status_code, response, msg