from sqlalchemy import Column, Integer, ForeignKey
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import BIGINT
from sqlalchemy.dialects.postgresql import VARCHAR
from sqlalchemy.types import Boolean
from .tblUsers import tblUsers

class tblHomedata(DeclarativeBase):
    __tablename__ = 'tblHomedata'

    id_homedata   = Column('id_homedata', Integer, primary_key=True)
    is_active     = Column('is_active', Boolean, nullable = False)
    tag           = Column('tag', VARCHAR(length=128), nullable=True)
    id_house      = Column('id_house', Integer, nullable=True)
    id_premise    = Column('id_premise', Integer, nullable=True)
    is_residential= Column('is_residential', Boolean, nullable = True)
    id_user       = Column('id_user', BIGINT, ForeignKey(tblUsers.id_user, ondelete='CASCADE'), nullable=False)
    city          = Column('city', VARCHAR(length=512), nullable=True)
    locality      = Column('locality', VARCHAR(length=512), nullable=True)
    street        = Column('street', VARCHAR(length=512), nullable=True)
    building      = Column('building', VARCHAR(length=128), nullable=True)
    apartment     = Column('apartment', VARCHAR(length=64), nullable=True)
    entrance      = Column('entrance', VARCHAR(length=64), nullable=True)
    floor         = Column('floor', VARCHAR(length=64), nullable=True)
