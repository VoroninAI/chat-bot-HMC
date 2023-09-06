from sqlalchemy import Column, Integer, ForeignKey
from .base import DeclarativeBase
from .enums import enumChatStatus
from .tblUsers import tblUsers

class tblChats(DeclarativeBase):
    __tablename__ = 'tblChats'

    id_chat = Column('id_log', Integer, primary_key=True)
    id_user = Column('id_user', Integer, ForeignKey(tblUsers.id_chat, ondelete='CASCADE'), nullable=False)
    status  = Column('status', enumChatStatus, nullable=False)
    stage   = Column('stage', Integer, nullable=True)

    def __repr__(self):
        return ""