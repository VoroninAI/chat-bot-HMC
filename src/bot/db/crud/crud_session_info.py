from sqlalchemy.orm import Session
from datetime import datetime
from ..models import Session_info_tabel


class CRUD_session_info:
    def __init__(self, model):
        self.model = model
    
    def add(self, 
            session: Session,
            start_time: datetime, 
            last_message_time: datetime, 
            is_end: bool, 
            user_id: int)  -> None:
        """Создание новой открытой сессии для пользователя.
        При этом все старые сессии закрываются.

        Args:
            session (Session): класс для создания сессии
            start_time (datetime): время первого сообщения в сессии
            last_message_time (datetime): время последнего сообщения в сессии
            is_end (bool): флаг закрытия сессии
            user_id (int): идентификатор пользователя в телеграмме
        """

        # закрываем предыдущие открытые сессии
        self.close_all_user_sessions(session, user_id)

        # начинаем новую сессию
        with session.begin() as db:
            new_row = self.model(start_time=start_time, 
                                last_message_time=last_message_time,
                                is_end=is_end, 
                                user_id=user_id)
            db.add(new_row)


    def close_all_user_sessions(self, session: Session, user_id: int):
        """Закрываем все открытые сессии пользователя

        Args:
            session (Session): класс для создания сессии
            user_id (int): идентификатор пользователя в телеграмме
        """
        with session.begin() as db:
            db.query(self.model) \
              .filter(self.model.user_id == user_id) \
              .update({'is_end': True})


    def get_id_open_session(self, session: Session, user_id : int) -> int:
        """Получаем id открытой сессии пользователя.
        Предполагается, что такая сессия одна.

        Args:
            session (Session): класс для создания сессии
            user_id (int): идентификатор пользователя в телеграмме

        Returns:
            int: id открытой сессии пользователя
        """
        with session.begin() as db:
            session_id = db.query(self.model) \
                           .filter(self.model.user_id == user_id,
                                   self.model.is_end  == False) \
                           .first()     

            if session_id is not None:
                session_id = int(session_id.session_id)
        # else:
        #     raise ProgrammingError('session not found')
        
        return session_id


session_info = CRUD_session_info(Session_info_tabel)