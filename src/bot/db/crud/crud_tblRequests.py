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
        print('set_fields')
        # TODO: заполнение полей заявки
        request_exists = self.exists(session, id_chat, 'DEFINING')

        if not request_exists:
            fields = {field_name: content}
            with session.begin() as db:
                new_row = self.model(id_chat = id_chat, 
                                     status = 'DEFINING',
                                     fields = fields)
                db.add(new_row)
            return
        
        fields = self.get_fields(session, id_chat)

        if fields is None:
            fields = {field_name: content}
        elif content != '' and not content is None:
            fields[field_name] = content

        with session.begin() as db:
            db.query(self.model) \
                .filter(tblRequests.id_chat == id_chat) \
                .filter(tblRequests.status == 'DEFINING') \
                .update({'fields': fields})


    def set_subclass(self, session: Session, id_chat: int, subclass: str) -> None:
        print('set_subclass')
        request_exists = self.exists(session, id_chat, 'DEFINING')

        if not request_exists:
            with session.begin() as db:
                new_row = self.model(id_chat = id_chat, 
                                     status = 'DEFINING',
                                     subclass = subclass)
                db.add(new_row)
            return

        with session.begin() as db:
            db.query(self.model) \
                .filter(tblRequests.id_chat == id_chat) \
                .filter(tblRequests.status == 'DEFINING') \
                .update({'subclass': subclass})


    # def subclass_append(self, session: Session, id_chat: int, subclass: int) -> None:
    #     request_exists = self.exists(session, id_chat, 'DEFINING')

    #     if not request_exists:
    #         with session.begin() as db:
    #             new_row = self.model(id_chat=id_chat, 
    #                                  status='DEFINING',
    #                                  subclass=subclass)
    #             db.add(new_row)
    #     else:
    #         cur_subclass = self.get_subclass(session, id_chat)
            
    #         if cur_subclass is None:
    #             cur_subclass = ''
            
    #         new_subclass = cur_subclass + '. ' + subclass
    #         new_subclass = new_subclass.split('start. ')
    #         new_subclass = new_subclass[0]
    #         new_subclass = re.sub('^\s+', '', new_subclass)
    #         new_subclass = re.sub('^\.+', '', new_subclass)

    #         with session.begin() as db:
    #             db.query(self.model) \
    #             .filter(tblRequests.id_chat==id_chat) \
    #             .filter(tblRequests.status=='DEFINING') \
    #             .update({'subclass': new_subclass})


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


    def get_class(self, session: Session, chat_id: str):
        with session.begin() as db:
            q = db.query(self.model) \
                  .filter(tblRequests.id_chat == chat_id) \
                  .filter(or_(tblRequests.status == 'DEFINING', 
                              tblRequests.status == 'IN_PROGRESS_1')) \
                  .first()

            if q is None:
                return None
            return q._class


    def get_fields(self, session: Session, id_chat: int) -> tblRequests:
        with session.begin() as db:
            request = db.query(tblRequests) \
                        .filter_by(id_chat=id_chat) \
                        .filter_by(status='DEFINING') \
                        .first()
        
            if request is None or request.fields is None:
                return None

            return request.fields


    def close_requests(self, session: Session, id_chat: int, new_status: str = 'ACCEPTED') -> None:
        with session.begin() as db:
            db.query(self.model) \
              .filter(tblRequests.id_chat==id_chat) \
              .filter(tblRequests.status=='DEFINING') \
              .update({'status': new_status})


    def update_fields(self, session: Session, id_chat: int, fields: dict):
        print('update_fields')
        request_fields = self.get_fields(session, id_chat)
        
        if request_fields is None:
            request_fields = fields
            with session.begin() as db:
                new_row = self.model(id_chat = id_chat, 
                                    status  = 'DEFINING',
                                    fields  = fields)
                db.add(new_row)
            return
        
        for key, value in fields.items():
            # if value == '' or value is None:
            #     continue
            request_fields[key] = value

        with session.begin() as db:
                db.query(self.model) \
                .filter(tblRequests.id_chat == id_chat) \
                .filter(tblRequests.status == 'DEFINING') \
                .update({'fields': request_fields})


    def clear_fields(self, session: Session, id_chat: int, fields: list):
        request_fields = self.get_fields(session, id_chat)

        if request_fields is None:
            with session.begin() as db:
                new_row = self.model(id_chat = id_chat, 
                                    status  = 'DEFINING',
                                    fields  = {})
                db.add(new_row)
            return
        
        for field in fields:
            if field in request_fields.keys():
                del request_fields[field]

        with session.begin() as db:
                db.query(self.model) \
                .filter(tblRequests.id_chat == id_chat) \
                .filter(tblRequests.status == 'DEFINING') \
                .update({'fields': request_fields})


tbl_requests = CRUD_tblRequests(tblRequests)