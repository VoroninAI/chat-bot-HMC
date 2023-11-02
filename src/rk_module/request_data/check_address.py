from typing import Union, Final
from pydantic import BaseModel, ValidationError

# Данные проверки адреса
class CheckAddress:
    PREFIX: Final[str] = 'checkAddress'

    class Input(BaseModel):
        Address: str

    class Output(BaseModel):
        exists: bool
        houseId: Union[int, None] = None
        premiseId: Union[int, None] = None
        isResidential: bool


# a = CheckAddress.Output(**{'exists': True, 'houseId': 12075, 'premiseId': 154407, 'isResidential': True})
# b = CheckAddress.Output(**{'exists': False, 'houseId': None, 'premiseId': None, 'isResidential': False})
# try:
#     c = CheckAddress.Output(**{'exists': False, 'houseId': None, 'premiseId': 3.5, 'isResidential': False})
# except ValidationError as e:
#     print(str(e))
#     print(e.errors())
#     print('a')

# print(a, b, c)