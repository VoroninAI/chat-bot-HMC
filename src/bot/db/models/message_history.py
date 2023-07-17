from sqlalchemy import Column, Integer, String, ForeignKey
from .base import DeclarativeBase
from .session_info import Session_info_tabel


class Message_history_tabel(DeclarativeBase):
    __tablename__ = 'message_history'

    message_id     = Column('message_id', Integer, primary_key=True)
    message_text   = Column('message', String)
    last_buttom_id = Column('last_buttom_id', Integer)
    time           = Column('time', String)
    session_id     = Column('session_id', Integer, ForeignKey(Session_info_tabel.session_id))
    street         = Column('street', String)
    house          = Column('house', String)
    entrance       = Column('entrance', String)
    floor          = Column('floor', String)
    apartment      = Column('apartment', Integer)
    person         = Column('person', Integer)
    words          = Column('words', Integer)

    def __repr__(self):
        return "{}".format(self.message_id)