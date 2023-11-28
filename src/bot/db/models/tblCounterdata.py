from sqlalchemy import Column, Integer, ForeignKey, REAL
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import VARCHAR, TEXT
from .tblHomedata import tblHomedata
from .enums import enumCtrType, enumtariffType

class tblCounterdata(DeclarativeBase):
    __tablename__ = 'tblCounterdata'

    id_counterdata = Column('id_counterdata', Integer, primary_key=True)
    id_homedata    = Column('id_homedata', Integer, ForeignKey(tblHomedata.id_homedata, ondelete='CASCADE'), nullable=False)
    id_meter   = Column('id_meter', Integer, nullable=False)
    counter_type   = Column('counter_type', enumCtrType, nullable=False)
    type_description  = Column('type_description', VARCHAR(length=1024), nullable=False)
    name  = Column('name', TEXT, nullable=False)
    location  = Column('location', VARCHAR(length=128), nullable=True)
    tariff_type   = Column('tariff_type', enumtariffType, nullable=False)
    previos_value   = Column('previos_value', REAL, nullable=False)
    current_value  = Column('current_value', REAL, nullable=True)