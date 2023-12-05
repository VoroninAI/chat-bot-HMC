from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.dialects.postgresql import BIGINT
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import TIMESTAMP, VARCHAR
from .enums import enumLogType
from .tblChats import tblChats

class tblLogs(DeclarativeBase):
    __tablename__ = 'tblLogs'

    id_log  = Column('id_log', Integer, primary_key=True)
    id_chat = Column('id_chat', BIGINT, ForeignKey(tblChats.id_chat, ondelete='CASCADE'), nullable=False)
    date    = Column('date', TIMESTAMP, nullable=False)
    type    = Column('type', enumLogType, nullable=False)
    message = Column('message', VARCHAR(length=1024), nullable=True)
    payload = Column('payload', VARCHAR(length=4096), nullable=True)
