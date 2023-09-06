from sqlalchemy import Column, Integer, ForeignKey
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import JSONB, UUID, TEXT
from .tblChats import tblChats
from .enums import enumReqStatus

class tblRequests(DeclarativeBase):
    __tablename__ = 'tblRequests'

    id_request     = Column('id_request', Integer, primary_key=True)
    id_chat        = Column('id_chat', Integer, ForeignKey(tblChats.id_chat, ondelete='CASCADE'), nullable=False)
    status         = Column('status', enumReqStatus, nullable=True)
    _class         = Column('class', Integer, nullable=True)
    subclass       = Column('subclass', Integer, nullable=True)
    fields         = Column('fields', JSONB, nullable=True)
    request_uuid   = Column('request_uuid', UUID, nullable=True)
    message_hist   = Column('message_hist', TEXT, nullable=True)

    def __repr__(self):
        return ""