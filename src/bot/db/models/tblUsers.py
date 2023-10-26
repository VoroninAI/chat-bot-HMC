from sqlalchemy import Column, Integer
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import VARCHAR

class tblUsers(DeclarativeBase):
    __tablename__ = 'tblUsers'

    id_user      = Column('id_user', Integer, primary_key=False)
    declarant_id = Column('declarant_id', VARCHAR(length=768), nullable=False)
    last_name    = Column('last_name', VARCHAR(length=768), nullable=True)
    first_name   = Column('first_name', VARCHAR(length=768), nullable=False)
    middle_name  = Column('middle_name', VARCHAR(length=768), nullable=True)
    phone_number = Column('phone_number', VARCHAR(length=16), nullable=False)
