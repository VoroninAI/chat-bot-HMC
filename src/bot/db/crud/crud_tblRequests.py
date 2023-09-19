import random
import uuid
from sqlalchemy.orm import Session
from ..models.tblRequests import tblRequests


class CRUD_tblRequests:
    def __init__(self, model):
        self.model = model


    def exists(self, session: Session, id_chat: int) -> bool:
        with session.begin() as db:
            q = db.query(self.model.id_chat) \
                  .filter_by(id_chat=id_chat) \
                  .first()
        return q is not None


    def add(self, 
            session: Session,
            id_chat: int,
            _class: int,
            fields: dict
            ) -> None:
        chat_exists = self.exists(session, id_chat)

        if not chat_exists:
            # Генерация случайных данных
            id_request = random.randint(1, 1000)
            status = random.choice(['IN_PROGRESS_2', 'IN_PROGRESS_1'])
            subclass = random.randint(1, 10)
            request_uuid = uuid.uuid4()
            message_hist = "Lorem ipsum dolor sit amet"

            # Создание новой записи
            with session.begin() as db:
                new_row = self.model(
                    id_request=id_request,
                    id_chat=id_chat,
                    status=status,
                    _class=_class,
                    subclass=subclass,
                    fields=fields,
                    request_uuid=request_uuid,
                    message_hist=message_hist
                )
                db.add(new_row)

tbl_requests = CRUD_tblRequests(tblRequests)