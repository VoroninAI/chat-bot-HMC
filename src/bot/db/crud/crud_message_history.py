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
            last_buttom_id: int,
            time: datetime) -> None:
        """Добавление нового сообщения в историю сообщений пользователя,
        с привязкой к открытой сессии пользователя

        Args:
            session (Session): класс для создания сессии
            user_id (int): идентификатор пользователя в телеграмме
            message_id (int): идентификатор сообщения в телеграмме
            message_text (str): текст сообщения
            last_buttom_id (int): id последней нажатой кнопки
            time (datetime): время сообщения
        """
        # находим id не закрытой сессии по пользователю
        id_open_session = session_info.get_id_open_session(session, user_id)
        
        # записываем новое сообщение в сессию
        with session.begin() as db:
            new_row = self.model(message_id=message_id, 
                                message_text=message_text,
                                last_buttom_id=last_buttom_id,
                                time=time, 
                                session_id=id_open_session)
            db.add(new_row)


    def get_last_buttom_id(self,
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
            last_buttom_id = db.query(self.model) \
                               .filter(self.model.session_id == id_open_session) \
                               .order_by(self.model.time.desc()) \
                               .first()
        
            if last_buttom_id is not None:
                last_buttom_id = int(last_buttom_id.last_buttom_id)
        # else:
        #     raise ProgrammingError('buttom not found')

        return last_buttom_id


message_history = CRUD_message_history(Message_history_tabel)