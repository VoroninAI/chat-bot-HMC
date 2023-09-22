from sqlalchemy.orm import Session
from sqlalchemy import update
from ..models.tblRequests import tblRequests
from ..models.enums import enumChatStatus


class CRUD_tblRequests:
    def __init__(self, model):
        self.model = model


    def exists(self, session: Session, id_chat: int, status: str) -> bool:
        with session.begin() as db:
            q = db.query(self.model.id_request) \
                  .filter_by(id_chat=id_chat) \
                  .filter_by(status=status) \
                  .first()
        return q is not None


    def set_class(self, 
                  session: Session,
                  id_chat: int,
                  _class: int,
                ) -> None:
        
        request_exists = self.exists(session, id_chat, 'DEFINING')

        if not request_exists:
            with session.begin() as db:
                new_row = self.model(id_chat=id_chat, 
                                     status='DEFINING',
                                     _class=_class)
                db.add(new_row)
        else:
            with session.begin() as db:
                q = db.query(self.model) \
                      .filter(tblRequests.id_chat==id_chat) \
                      .filter(tblRequests.status=='DEFINING') \
                      .update({'_class': _class})


    def close_requests(self, session: Session, id_chat: int) -> None:
        with session.begin() as db:
            q = db.query(self.model) \
                  .filter(tblRequests.id_chat==id_chat) \
                  .filter(tblRequests.status=='DEFINING') \
                  .update({'status': 'ACCEPTED'})


tbl_requests = CRUD_tblRequests(tblRequests)