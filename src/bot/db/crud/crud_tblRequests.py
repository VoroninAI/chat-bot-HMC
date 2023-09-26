from sqlalchemy.orm import Session
from ..models.tblRequests import tblRequests
import json


class CRUD_tblRequests:
    def __init__(self, model):
        self.model = model


    # def exists(self, session: Session, id_chat: int) -> bool:
    #     with session.begin() as db:
    #         q = db.query(self.model.id_chat) \
    #               .filter_by(id_chat=id_chat) \
    #               .first()
    #     return q is not None

    def exists(self, session: Session, id_chat: int, status: str) -> bool:
            with session.begin() as db:
                q = db.query(self.model.id_request) \
                    .filter_by(id_chat=id_chat) \
                    .filter_by(status=status) \
                    .first()
            return q is not None


    def get_request_by_id_chat(self, session: Session, id_chat: int) -> tblRequests:
        with session.begin() as db:
            request = db.query(tblRequests) \
                        .filter_by(id_chat=id_chat) \
                        .filter_by(status='DEFINING') \
                        .first()
            
            if request is None or request.fields is None:
                return None
            
            return json.loads(request.fields)


    def set_ner(self, session: Session, id_chat: int, ner_json: json) -> None:
        request_exists = self.exists(session, id_chat, 'DEFINING')

        if not request_exists:
            with session.begin() as db:
                new_row = self.model(id_chat=id_chat, 
                                     status='DEFINING',
                                     fields=ner_json)
                db.add(new_row)
        else:
            with session.begin() as db:
                q = db.query(self.model) \
                    .filter(tblRequests.id_chat==id_chat) \
                    .filter(tblRequests.status=='DEFINING') \
                    .update({'fields': ner_json})
        

tbl_requests = CRUD_tblRequests(tblRequests)