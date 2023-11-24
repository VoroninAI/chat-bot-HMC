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
    'COLD_WATER',
    'HOT_WATER', 
    'ELECTRICITY', name='enumCtrType')

enumtariffType = ENUM(
    'SINGLE_TARIFF',
    'DOUBLE_TARIFF', 
    'MULTIPLE_TARIFF', name='enumtariffType')
