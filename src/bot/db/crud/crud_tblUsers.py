from sqlalchemy.orm import Session
from ..models.tblUsers import tblUsers


class CRUD_tblUsers:
    def __init__(self, model):
        self.model = model 


    def exists(self, session: Session, id_user: int) -> bool:
        """Проверка существование записе о пользователе по id

        Args:
            session (Session): класс для создания сессии
            id_user (int): идентификатор пользователя в телеграмме

        Returns:
            bool: True если запись о пользователе существует в таблице.
            False иначе
        """
        with session.begin() as db:
            request = db.query(self.model.id_user) \
                        .filter_by(id_user=id_user) \
                        .first()
            return request is not None


    def add(self, 
            session: Session, 
            id_user: int, 
            last_name: str = None, 
            first_name: str = None, 
            middle_name: str = None, 
            phone_number: str = None) -> None:
        """Добавление записи о новом ползователе в БД.
        Если пользователь уже существует, данные не добавляются.

        Args:
            session (Session): класс для создания сессии
            id_user (int): идентификатор пользователя в телеграмме
        """
        user_exists = self.exists(session, id_user)
        
        # добавляем пользователя, если он еще не был добавлен
        if not user_exists:
            with session.begin() as db:
                new_row = self.model(id_user=id_user, 
                                     last_name=last_name, 
                                     first_name=first_name, 
                                     middle_name=middle_name, 
                                     phone_number=phone_number)
                db.add(new_row)
    

    def get_declarant_id(self, session: Session, id_user: int) -> None:
        with session.begin() as db:
            request = db.query(self.model.declarant_id) \
                        .filter_by(id_user = id_user) \
                        .first()
            
            if request is None:
                return None

            return request.declarant_id


    def get_user_data(self, 
            session: Session, 
            id_user: int) -> None:

        user_exists = self.exists(session, id_user)
        
        if not user_exists:
            return {}
        
        with session.begin() as db:
            request = db.query(self.model.last_name, self.model.first_name, 
                               self.model.middle_name, self.model.phone_number) \
                        .filter_by(id_user = id_user) \
                        .first()
            
            if request is None:
                return {}

            user_data = {'last_name': request.last_name, 
                        'first_name': request.first_name,
                        'middle_name': request.middle_name,
                        'phone_number': request.phone_number}
            return user_data


    def get_declarant_id(self, session: Session, id_user: int) -> None:
        with session.begin() as db:
            request = db.query(self.model.declarant_id) \
                        .filter_by(id_user = id_user) \
                        .first()
            
            if request is None:
                return None

            return request.declarant_id


    def get_phone_number(self, session: Session, id_user: int) -> None:
        with session.begin() as db:
            request = db.query(self.model.phone_number) \
                        .filter_by(id_user = id_user) \
                        .first()
            
            if request is None:
                return None

            return request.phone_number


    def update_field(self, session: Session, id_user: int, field_name: str, content: str) -> None:
        is_user_exists = self.exists(session, id_user)
        
        if not is_user_exists:
            with session.begin() as db:
                new_row = self.model(id_user=id_user)
                db.add(new_row)

        with session.begin() as db:
            db.query(self.model) \
            .filter(tblUsers.id_user==id_user) \
            .update({field_name: content})


tbl_users = CRUD_tblUsers(tblUsers)
