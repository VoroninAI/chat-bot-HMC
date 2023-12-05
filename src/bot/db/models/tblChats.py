from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import BIGINT
from .base import DeclarativeBase
from .enums import enumChatStatus
from .tblUsers import tblUsers

class tblChats(DeclarativeBase):
    __tablename__ = 'tblChats'

    id_chat = Column('id_chat', BIGINT, primary_key=True)
    id_user = Column('id_user', BIGINT, ForeignKey(tblUsers.id_user, ondelete='CASCADE'), nullable=False)
    status  = Column('status', enumChatStatus, nullable=False)
    stage   = Column('stage', Integer, nullable=True)
