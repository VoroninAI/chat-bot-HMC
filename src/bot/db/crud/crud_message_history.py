from sqlalchemy.orm import Session
from datetime import datetime
from .crud_session_info import session_info
from ..models import Message_history_tabel


class CRUD_message_history:
    def __init__(self, model):
        self.model = model


    def add(self, 
            session: Session,
            user_id: int,
            message_id: int, 
            message_text: str, 
            last_button_id: int,
            time: datetime) -> None:
        """Добавление нового сообщения в историю сообщений пользователя,
        с привязкой к открытой сессии пользователя

        Args:
            session (Session): класс для создания сессии
            user_id (int): идентификатор пользователя в телеграмме
            message_id (int): идентификатор сообщения в телеграмме
            message_text (str): текст сообщения
            last_button_id (int): id последней нажатой кнопки
            time (datetime): время сообщения
        """
        # находим id не закрытой сессии по пользователю
        id_open_session = session_info.get_id_open_session(session, user_id)
        
        # записываем новое сообщение в сессию
        with session.begin() as db:
            new_row = self.model(message_id=message_id, 
                                message_text=message_text,
                                last_button_id=last_button_id,
                                time=time, 
                                session_id=id_open_session)
            db.add(new_row)


    def get_last_button_id(self,
                           session: Session,
                           user_id : int) -> int:
        """Поиск id последней нажатой пользователем кнопки 
        в открытой сессии.

        Args:
            user_id (int): идентификатор пользователя в телеграмме

        Returns:
            int: id последней нажатой пользователем кнопки
        """
        # находим id не закрытой сессии по пользователю
        id_open_session = session_info.get_id_open_session(session, user_id)

        with session.begin() as db:
            last_button_id = db.query(self.model) \
                               .filter(self.model.session_id == id_open_session) \
                               .order_by(self.model.time.desc()) \
                               .order_by(self.model.last_button_id.desc()) \
                               .first()
        
            if last_button_id is not None:
                last_button_id = int(last_button_id.last_button_id)
        # else:
        #     raise ProgrammingError('button not found')

        return last_button_id


message_history = CRUD_message_history(Message_history_tabel)