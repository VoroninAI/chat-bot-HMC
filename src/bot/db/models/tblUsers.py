from sqlalchemy import Column, Integer
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import VARCHAR

class tblUsers(DeclarativeBase):
    __tablename__ = 'tblUsers'

    id_user      = Column('id_user', Integer, primary_key=True)
    tag          = Column('tag', VARCHAR(length=128), nullable=True)
    fullname     = Column('fullname', VARCHAR(length=768), nullable=True)
    phone_number = Column('phone_number', VARCHAR(length=16), nullable=True)

    def __repr__(self):
        return ""