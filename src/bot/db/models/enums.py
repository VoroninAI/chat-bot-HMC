from sqlalchemy.dialects.postgresql import ENUM

enumLogType = ENUM(
    'INFO',
    'WARNING',
    'ERROR',
    'FATAL', name='enumLogType')

enumChatStatus = ENUM(
    'SMART_REQUEST', 
    'MAN_REQUEST', 
    'EDIT_PSAMPLE',
    'LINK_PHONE', 
    'CREATE_PSAMPLE',
    'IDLE',
    'EDIT_FORM', name='enumChatStatus')

enumReqStatus = ENUM(
    'DEFINING', 
    'IN_PROGRESS_1', 
    'CONFIRMED', 
    'IN_PROGRESS_2', 
    'ACCEPTED',
    'ERROR',
    'TIMEOUT', name='enumReqStatus')

enumPtrName = ENUM(
    'HELP', 
    'ABOUT', 
    'START', name='enumPtrName')

enumCtrType = ENUM(
    '1901',
    '1902',
    '1903',
    '1904',
    '1905',
    '1906',
    '7',
    '8',
    '9',
    '10',
    '11',
    '12',
    '13', name='enumCtrType')

enumtariffType = ENUM(
    '1',
    '2', 
    '3', name='enumtariffType')
