from sqlalchemy import Column, Integer, ForeignKey
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import VARCHAR
from .tblHomedata import tblHomedata

class tblCounterdata(DeclarativeBase):
    __tablename__ = 'tblCounterdata'

    id_counterdata = Column('id_counterdata', Integer, primary_key=True)
    id_homedata    = Column('id_homedata', Integer, ForeignKey(tblHomedata.id_homedata, ondelete='CASCADE'), nullable=False)
    counter_type   = Column('counter_type', VARCHAR(length=10), nullable=False)
    counter_place  = Column('counter_place', VARCHAR(length=10), nullable=False)
