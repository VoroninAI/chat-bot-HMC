from sqlalchemy import Column, Integer, ForeignKey
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import VARCHAR
from .tblUsers import tblUsers

class tblHomedata(DeclarativeBase):
    __tablename__ = 'tblHomedata'

    id_homedata  = Column('id_homedata', Integer, primary_key=True)
    tag          = Column('tag', VARCHAR(length=128), nullable=False)
    id_user      = Column('id_user', Integer, ForeignKey(tblUsers.id_user, ondelete='CASCADE'), nullable=False)
    street       = Column('street', VARCHAR(length=512), nullable=True)
    building     = Column('building', VARCHAR(length=128), nullable=True)
    apartment    = Column('apartment', VARCHAR(length=64), nullable=True)
    entrance     = Column('entrance', VARCHAR(length=64), nullable=True)
    floor        = Column('floor', VARCHAR(length=64), nullable=True)
