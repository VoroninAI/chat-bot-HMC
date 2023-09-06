from sqlalchemy import Column, Integer, ForeignKey
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import VARCHAR
from .enums import enumChatStatus
from .tblChats import tblChats

class tblTickets(DeclarativeBase):
    __tablename__ = 'tblTickets'

    id_ticket   = Column('id_ticket', Integer, primary_key=True)
    ticket      = Column('ticket', VARCHAR(16), nullable=False)
    id_chat     = Column('id_chat', Integer, ForeignKey(tblChats.id_chat, ondelete='CASCADE'), nullable=False)
    expt_status = Column('expt_status', enumChatStatus, nullable=False)
    expt_stage  = Column('expt_stage', Integer, nullable=False)

    def __repr__(self):
        return ""