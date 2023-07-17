from sqlalchemy import Column, Integer, String
from .base import DeclarativeBase


class User_info_tabel(DeclarativeBase):
    __tablename__ = 'user_info'

    user_id      = Column('user_id', Integer, primary_key=True)
    phone_number = Column('phone_number', String)
    last_name    = Column('last_name', String)
    first_name   = Column('first_name', String)
    surname      = Column('surname', String)
    street       = Column('street', String)
    house        = Column('house', String)
    apartment    = Column('apartment', Integer)
    floor        = Column('floor', Integer)
    entrance     = Column('entrance', Integer)

    def __repr__(self):
        return "(user_id={}, phone_number={}, last_name={}, \
            first_name={}, surname={}, street={}, house={}, \
            apartment={}, floor={}, entrance={})"\
            .format(self.user_id, self.phone_number, self.last_name,
                    self.first_name, self.surname, self.street, self.house,
                    self.apartment, self.floor, self.entrance)