from typing import Union, Final
from pydantic import BaseModel
from libs.rk.request_data.meters import MetersInfo

class AddressInfo(BaseModel):
    declarantId: Union[int, None] = None
    declarantLastName: Union[str, None] = None
    declarantFirstName: Union[str, None] = None
    declarantMiddleName: Union[str, None] = None

    houseId: Union[int, None] = None
    premiseId: Union[int, None] = None
    isResidential: bool

    region: Union[str, None] = None
    city: Union[str, None] = None
    locality: Union[str, None] = None
    street: Union[str, None] = None
    houseNumber: str
    premiseNumber: str
    entranceNumber: Union[str, None] = None
    floorNumber: Union[str, None] = None
    
    declarantFullName: Union[str, None] = None
    isResidential: bool
    meters: list[MetersInfo] = []

# Данные для получения информации о жильце
class GetDeclarant:
    PREFIX: Final[str] = 'getDeclarant'

    class Input(BaseModel):
        PhoneNumber: str

    class Output(BaseModel):
        exists: bool
        addresses: list[AddressInfo] = []
