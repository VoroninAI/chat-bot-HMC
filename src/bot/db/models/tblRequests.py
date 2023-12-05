from sqlalchemy import Column, Integer, ForeignKey
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import JSONB, UUID, TEXT, BIGINT
from sqlalchemy import ForeignKey
from .tblChats import tblChats
from .enums import enumReqStatus

class tblRequests(DeclarativeBase):
    __tablename__ = 'tblRequests'

    id_request     = Column('id_request', Integer, primary_key=True)
    id_chat        = Column('id_chat', BIGINT, ForeignKey(tblChats.id_chat, ondelete='CASCADE'), nullable=False)
    status         = Column('status', enumReqStatus, nullable=True)
    _class         = Column('_class', Integer, nullable=True)
    subclass       = Column('subclass', TEXT, nullable=True)
    fields         = Column('fields', JSONB, nullable=True)
    id_appeal      = Column('id_appeal', Integer, nullable=True)
    appeal_number  = Column('appeal_number', TEXT, nullable=True)
    message_hist   = Column('message_hist', TEXT, nullable=True)


