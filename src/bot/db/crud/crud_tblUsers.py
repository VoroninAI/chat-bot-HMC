from sqlalchemy.orm import Session
from ..models.tblUsers import tblUsers


class CRUD_tblUsers:
    def __init__(self, model):
        self.model = model


    def exists(self, session: Session, user_id: int) -> bool:
        """Проверка существование записе о пользователе по id

        Args:
            session (Session): класс для создания сессии
            user_id (int): идентификатор пользователя в телеграмме

        Returns:
            bool: True если запись о пользователе существует в таблице.
            False иначе
        """
        with session.begin() as db:
            q = db.query(self.model.user_id) \
                  .filter_by(user_id=user_id) \
                  .first()
        return q is not None


    def add(self, 
            session: Session, 
            user_id: int, 
            fullname: str = None, 
            phone_number: str = None) -> None:
        """Добавление записи о новом ползователе в БД.
        Если пользователь уже существует, данные не добавляются.

        Args:
            session (Session): класс для создания сессии
            user_id (int): идентификатор пользователя в телеграмме
        """
        user_exists = self.exists(session, user_id)
        
        # добавляем пользователя, если он еще не был добавлен
        if not user_exists:
            with session.begin() as db:
                new_row = self.model(user_id=user_id, 
                                     fullname=fullname, 
                                     phone_number=phone_number)
                db.add(new_row)


tbl_users = CRUD_tblUsers(tblUsers)