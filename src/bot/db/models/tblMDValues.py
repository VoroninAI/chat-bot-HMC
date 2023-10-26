from sqlalchemy import Column, Integer, ForeignKey
from .base import DeclarativeBase
from sqlalchemy.dialects.postgresql import VARCHAR, TEXT, REAL
from .tblHomedata import tblHomedata
from .tblCounterdata import tblCounterdata
from .enums import enumtariffType

class tblMDValues(DeclarativeBase):
    __tablename__ = 'tblMDValues'

    id_value = Column('id_value', Integer, primary_key=True)
    id_counterdata    = Column('id_counterdata', Integer, ForeignKey(tblCounterdata.id_counterdata, ondelete='CASCADE'), nullable=False)
    tariff_type   = Column('tariff_type', enumtariffType, nullable=False)
    previos_value   = Column('previos_value', REAL, nullable=False)
    current_value  = Column('current_value', REAL, nullable=True)
