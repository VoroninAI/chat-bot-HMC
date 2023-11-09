from typing import Union
from pydantic import BaseModel

# данные по значениям ПУ
class MetersValues(BaseModel):
    tariffType: int = 1
    previousValue: float = 0.0
    currentValue: Union[float, None] = None

# полные данные по ПУ
class MetersInfo(BaseModel):
    meterId: Union[int, None]
    type: int
    typeDescription: str
    name: Union[str, None]
    location: Union[str, None] = None
    values: list[MetersValues] = []
