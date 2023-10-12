from typing import Union, Final
from pydantic import BaseModel
from request_data.meters import MetersInfo

class AddressInfo(BaseModel):
    Address: str
    DeclarantId: Union[int, None] = None
    DeclarantFullName: Union[str, None] = None
    HouseId: Union[int, None] = None
    PremiseId: Union[int, None] = None
    IsResidential: bool
    Meters: Union[MetersInfo, None] = None

# Данные для получения информации о жильце
class GetDeclarant:
    PREFIX: Final[str] = 'getDeclarant'

    class Input(BaseModel):
        PhoneNumber: str

    class Output(BaseModel):
        Exists: bool
        Addresses: list[AddressInfo] = []
