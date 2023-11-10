from sqlalchemy.orm import Session
from sqlalchemy import update
from ..models.tblRequests import tblRequests
from ..models.enums import enumChatStatus
from sqlalchemy import or_
import json
import re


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


    def set_class(self, session: Session, id_chat: int, _class: int) -> None:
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

    
    def set_fields(self, session: Session, id_chat: int, id_user: int, field_name: str, content: str) -> None:
        # TODO: заполнение полей заявки
        request_exists = self.exists(session, id_chat, 'DEFINING')

        if not request_exists:
            fields = {field_name: content}
            with session.begin() as db:
                new_row = self.model(id_chat=id_chat, 
                                     status='DEFINING',
                                     fields=fields)
                db.add(new_row)
        else:
            fields = self.get_request_fields(session, id_chat, id_user)

            if fields is None:
                fields = {field_name: content}
            else:
                fields[field_name] = content

            with session.begin() as db:
                db.query(self.model) \
                  .filter(tblRequests.id_chat==id_chat) \
                  .filter(tblRequests.status=='DEFINING') \
                  .update({'fields': fields})


    def subclass_append(self, session: Session, id_chat: int, subclass: int) -> None:
        request_exists = self.exists(session, id_chat, 'DEFINING')

        if not request_exists:
            with session.begin() as db:
                new_row = self.model(id_chat=id_chat, 
                                     status='DEFINING',
                                     subclass=subclass)
                db.add(new_row)
        else:
            cur_subclass = self.get_subclass(session, id_chat)
            
            if cur_subclass is None:
                cur_subclass = ''
            
            new_subclass = cur_subclass + '. ' + subclass

            print(f'1 {new_subclass=}')
            new_subclass = new_subclass.split('start. ')
            new_subclass = new_subclass[0]
            new_subclass = re.sub('^\s+', '', new_subclass)
            new_subclass = re.sub('^\.+', '', new_subclass)
            print(f'2 {new_subclass=}')
            with session.begin() as db:
                db.query(self.model) \
                .filter(tblRequests.id_chat==id_chat) \
                .filter(tblRequests.status=='DEFINING') \
                .update({'subclass': new_subclass})


    def set_ner(self, session: Session, id_chat: int, ner_json: json) -> None:
        request_exists = self.exists(session, id_chat, 'DEFINING')
        # TODO: заменить затирание полей на обновление не пустых полей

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


    def get_subclass(self, session: Session, id_chat: str):
        with session.begin() as db:
            q = db.query(self.model) \
                .filter(tblRequests.id_chat==id_chat) \
                .filter(or_(tblRequests.status == 'DEFINING', 
                            tblRequests.status == 'IN_PROGRESS_1')) \
                .first()

            if q is None or q.subclass is None:
                return None
            return q.subclass


    def get_request_class(self, session: Session, chat_id: str):
        with session.begin() as db:
            q = db.query(self.model) \
                  .filter(tblRequests.id_chat==chat_id) \
                  .filter(or_(tblRequests.status == 'DEFINING', 
                              tblRequests.status == 'IN_PROGRESS_1')) \
                  .first()

            if q is None:
                return None
            return q._class

         
    # def get_request_by_id_chat(self, session: Session, id_chat: int) -> tblRequests:
    #     with session.begin() as db:
    #         request = db.query(tblRequests) \
    #                     .filter_by(id_chat=id_chat) \
    #                     .filter_by(status='DEFINING') \
    #                     .first()
            
    #         if request is None or request.fields is None:
    #             return None
    #         # if fields is None:

    #         return json.loads(request.fields)
        
    def get_request_by_id_chat(self, session: Session, id_chat: int) -> tblRequests:
        with session.begin() as db:
            request = db.query(tblRequests) \
                        .filter_by(id_chat=id_chat) \
                        .filter_by(status='DEFINING') \
                        .first()
        
            if request is None or request.fields is None:
                return None

            return request.fields
        

    def get_request_by_id_chat_not_json(self, session: Session, id_chat: int) -> tblRequests:
        with session.begin() as db:
            request = db.query(tblRequests) \
                        .filter_by(id_chat=id_chat) \
                        .filter_by(status='DEFINING') \
                        .first()
            

            if request is None:
            
                return None
            
            if request.fields is None:
                return {}
            return request.fields


    def close_requests(self, session: Session, id_chat: int) -> None:
        with session.begin() as db:
            q = db.query(self.model) \
                  .filter(tblRequests.id_chat==id_chat) \
                  .filter(tblRequests.status=='DEFINING') \
                  .update({'status': 'ACCEPTED'})
            

    def close_requests_with_status(self, session: Session, id_chat: int, new_status: str) -> None:
        with session.begin() as db:
            q = db.query(self.model) \
                  .filter(tblRequests.id_chat==id_chat) \
                  .filter(tblRequests.status=='DEFINING') \
                  .update({'status': new_status})


    def get_request_fields(self, session: Session, id_user: int, id_chat: int):
        with session.begin() as db:
            request = db.query(self.model) \
                        .filter(tblRequests.id_chat==id_chat) \
                        .filter(tblRequests.status=='DEFINING') \
                        .first()

            if request is None or request.fields is None:
                return None

            return request.fields


    def update_fields(self, session: Session, id_chat: int, fields: dict):
        request_fields = self.get_request_by_id_chat(session, id_chat)
        
        if request_fields is None:
            request_fields = fields
        else:
            for key, value in fields.items():
                request_fields[key] = value

        with session.begin() as db:
                db.query(self.model) \
                  .filter(tblRequests.id_chat==id_chat) \
                  .filter(tblRequests.status=='DEFINING') \
                  .update({'fields': request_fields})
                

tbl_requests = CRUD_tblRequests(tblRequests)