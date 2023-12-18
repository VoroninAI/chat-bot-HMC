from sqlalchemy import Column, Integer, ForeignKey
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import REAL
from .tblCounterdata import tblCounterdata
from .enums import enumtariffType

class tblMDValues(DeclarativeBase):
    __tablename__ = 'tblMDValues'

    id_value       = Column('id_value', Integer, primary_key=True)
    id_counterdata = Column('id_counterdata', Integer, ForeignKey(tblCounterdata.id_counterdata, ondelete='CASCADE'), nullable=False)
    tariff_type    = Column('tariff_type', Integer, nullable=True)
    previos_value  = Column('previos_value', REAL, nullable=True)
    current_value  = Column('current_value', REAL, nullable=True)