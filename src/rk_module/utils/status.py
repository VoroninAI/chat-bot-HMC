from enum import IntEnum

class Status(IntEnum):
    OK = 200
    INPUT_ERROR = -1
    INTERNAL_ERROR = -2
    API_KEY_ERROR = 403
    VALIDATION_ERROR = 400
    HCS_ERROR = 500

print(Status.OK.value)
    