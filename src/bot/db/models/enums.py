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
    'VIEW_PSAMPLE', 
    'CREATE_PSAMPLE', name='enumChatStatus')

enumReqStatus = ENUM(
    'DEFINING', 
    'IN_PROGRESS_1', 
    'CONFIRMED', 
    'IN_PROGRESS_2', 
    'ACCEPTED', name='enumReqStatus')

enumPtrName = ENUM(
    'HELP', 
    'CONTACTS', 
    'ABOUT', 
    'START', name='enumPtrName')