from sqlalchemy import Column, Integer, DateTime, Boolean, ForeignKey
from .base import DeclarativeBase
from .user_info import User_info_tabel


class Session_info_tabel(DeclarativeBase):
    __tablename__ = 'session_info'

    session_id        = Column(Integer, primary_key=True, autoincrement=True)
    start_time        = Column('start_time', DateTime)
    last_message_time = Column('last_message_time', DateTime)
    is_end            = Column('is_end', Boolean)
    # last_message_id   = Column('last_message_id', Integer, ForeignKey(Message_history_tabel.message_id))
    user_id           = Column('user_id', Integer, ForeignKey(User_info_tabel.user_id))

    def __repr__(self):
        return "(session_id={}, last_message_time={}, is_end={}, user_id={})"\
            .format(self.session_id, self.start_time, self.last_message_time,
                    self.is_end, self.user_id)