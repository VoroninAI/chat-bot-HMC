from sqlalchemy import Column, Integer, String, ForeignKey
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import TIMESTAMP, VARCHAR
from .enums import enumLogType
from .tblChats import tblChats

class tblMessages(DeclarativeBase):
    __tablename__ = 'tblMessages'

    id_message     = Column('id_message', Integer, primary_key=True)
    tg_id_message  = Column('tg_id_message', Integer, nullable=False)
    id_chat        = Column('id_chat', Integer, ForeignKey(tblChats.id_chat, ondelete='CASCADE'), nullable=False)
    message_text   = Column('message_text', VARCHAR(length=4096), nullable=True)
    last_button_id = Column('last_button_id', Integer, nullable=True)
    time           = Column('time', TIMESTAMP, nullable=False)

    def __repr__(self):
        return ""