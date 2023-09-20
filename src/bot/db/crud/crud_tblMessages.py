from sqlalchemy.orm import Session
from datetime import datetime
from ..models.tblMessages import tblMessages


class CRUD_tblMessages:
    def __init__(self, model):
        self.model = model


    def add(self, 
            session: Session,
            id_chat: int,
            tg_id_message: int, 
            message_text: str, 
            last_button_id: int,
            time: datetime) -> None:
        """Добавление нового сообщения в историю сообщений пользователя,
        с привязкой к открытой сессии пользователя

        Args:
            session (Session): класс для создания сессии
            chat_id (int): идентификатор чата в телеграмме
            message_id (int): идентификатор сообщения в телеграмме
            message_text (str): текст сообщения
            last_button_id (int): id последней нажатой кнопки
            time (datetime): время сообщения
        """
        print(f'set class {last_button_id}')
        with session.begin() as db:
            new_row = self.model(tg_id_message=tg_id_message, 
                                message_text=message_text,
                                last_button_id=last_button_id,
                                time=time, 
                                id_chat=id_chat)
            db.add(new_row)


    def get_last_button_id(self,
                           session: Session,
                           id_chat : int) -> int:
        """Поиск id последней нажатой пользователем кнопки 
        в открытой сессии.

        Args:
            chat_id (int): идентификатор чата в телеграмме

        Returns:
            int: id последней нажатой пользователем кнопки
        """
        with session.begin() as db:
            query = db.query(self.model) \
                      .filter(self.model.id_chat == id_chat) \
                      .order_by(self.model.id_message.desc()) \
                      .first()

            # выводится не последний записанный класс
            if query is not None and query.last_button_id is not None:
                last_button_id = int(query.last_button_id)
                return last_button_id

            else:
                return None


tbl_messages = CRUD_tblMessages(tblMessages)