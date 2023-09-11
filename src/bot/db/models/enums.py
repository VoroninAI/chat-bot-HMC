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
    'IDLE', name='enumChatStatus')

enumReqStatus = ENUM(
    'DEFINING', 
    'IN_PROGRESS_1', 
    'CONFIRMED', 
    'IN_PROGRESS_2', 
    'ACCEPTED', name='enumReqStatus')

enumPtrName = ENUM(
    'HELP', 
    'ABOUT', 
    'START', name='enumPtrName')