from typing import Union, Final
from pydantic import BaseModel

# Данные проверки адреса
class AddAppeal:
    PREFIX: Final[str] = 'addAppeal'

    class Input(BaseModel):
        HouseId: int
        PremiseId: int
        IsResidential: bool = True
        DeclarantId: int
        PhoneNumber: str
        Description: Union[str, None] = None
        AiDescription: Union[str, None] = None
        AppealWorkGroupName: str
        AppealWorkName: str

    class Output(BaseModel):
        appealId: int
        appealNumber: str