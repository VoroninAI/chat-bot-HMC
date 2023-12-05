from sqlalchemy.orm import Session
from datetime import datetime
from ..models.tblMessages import tblMessages
from datetime import datetime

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
        with session.begin() as db:
            new_row = self.model(tg_id_message=tg_id_message, 
                                message_text=message_text,
                                last_button_id=last_button_id,
                                time=time, 
                                id_chat=id_chat)
            db.add(new_row)


    def is_recent_message(self, session: Session, id_chat: int) -> bool:
        """Проверяет, было ли добавлено последнее сообщение более 20 минут назад.

        Args:
            session (Session): класс для создания сессии
            id_chat (int): идентификатор чата в телеграмме

        Returns:
            bool: True, если последнее сообщение было добавлено менее 20 минут  назад, False в противном случае
        """
        with session.begin() as db:
            last_message = db.query(tblMessages) \
                .filter(tblMessages.id_chat == id_chat) \
                .order_by(tblMessages.id_message.desc()) \
                .first()

            if last_message is None:
                return False

            current_time = datetime.now()
            time_difference = current_time - last_message.time

            # TODO: не хардкодить timeout
            if time_difference.total_seconds() <= 1200:  # 20 minutes in seconds
                return True
            else:
                return False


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
                    .order_by(self.model.time.desc()) \
                    .order_by(self.model.last_button_id.desc()) \
                    .first()
            #   .order_by(self.model.id_message.desc()) \
                    
            # выводится не последний записанный класс
            if query is not None and query.last_button_id is not None:
                last_button_id = int(query.last_button_id)
                return last_button_id

            else:
                return None


tbl_messages = CRUD_tblMessages(tblMessages)