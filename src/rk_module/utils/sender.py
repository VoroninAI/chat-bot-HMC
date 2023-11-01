import requests
import json

from utils.config import settings

class Sender:
    def __init__(self) -> None:
        self.url = settings.API_URL
        self.api_key = settings.API_KEY
        self.headers = {
            "X-Api-Key": self.api_key,
            "Content-Type": "application/json"
        }

    def send(self, data: dict) -> tuple[int, dict]:
        try:
            response = requests.post(self.url, headers=self.headers, data=json.dumps(data))
            status_code = response.status_code
        except:
            return -1, {}
        
        return status_code, response.json()