from sqlalchemy import Column, Integer
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import TEXT
from .enums import enumPtrName

class tblBoxTextPatterns(DeclarativeBase):
    __tablename__ = 'tblBoxTextPatterns'

    id_pattern     = Column('id_pattern', Integer, primary_key=True)
    name           = Column('name', enumPtrName, nullable=False)
    pattern        = Column('pattern', TEXT, nullable=False)

    def __repr__(self):
        return ""