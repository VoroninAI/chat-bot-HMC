import enum
from typing import Union
from pydantic import BaseModel

# данные по типам тарифов ПУ
class enumTarrifType(enum.Enum):
    NONE = 0
    SINGLE = 1
    DOUBLE = 2
    MULTIPLE = 3

# данные по значениям ПУ
class MetersValues(BaseModel):
    TariffType: enumTarrifType = enumTarrifType.NONE
    PreviousValue: float = 0.0
    CurrentValue: float = 0.0

# данные по типам счетчиков
# TODO: уточнить у Кирилла
class enumMeterType(enum.Enum):
    NONE = 1

# полные данные по ПУ
class MetersInfo(BaseModel):
    MeterId: int = -1
    Type: enumMeterType = enumMeterType.NONE
    TypeDescription: str = ""
    Name: str = ""
    Location: Union[str, None] = None
    Values: list[MetersValues] = []
