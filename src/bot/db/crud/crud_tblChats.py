from sqlalchemy.orm import Session
from ..models.tblChats import tblChats
from ..models.enums import enumChatStatus


class CRUD_tblChats:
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
            chat_id: int,
            id_user: int,
            status: enumChatStatus,
            stage: int
            ) -> None:
        
        chat_exists = self.exists(session, chat_id)

        if not chat_exists:
            with session.begin() as db:
                new_row = self.model(id_chat=chat_id, 
                                    id_user=id_user,
                                    status=status,
                                    stage=stage)
                db.add(new_row)


    def get_user_by_chat_id(self, session: Session, id_chat: int) -> int:
        chat_exists = self.exists(session, id_chat)

        if chat_exists:
            with session.begin() as db:
                q = db.query(self.model) \
                      .filter(self.model.id_chat == id_chat) \
                      .first()

                if q is not None:
                    id_user = int(q.id_user)
                    return id_user


    def get_stage(self, session: Session, id_chat: int) -> int:
        chat_exists = self.exists(session, id_chat)

        if chat_exists:
            with session.begin() as db:
                q = db.query(self.model) \
                      .filter(self.model.id_chat == id_chat) \
                      .first()

                if q is not None:
                    stage = int(q.stage)
                    return stage


    def set_stage(self, session: Session, id_chat: int, stage: int) -> int:
        chat_exists = self.exists(session, id_chat)

        if chat_exists:
            with session.begin() as db:
                q = db.query(self.model) \
                      .filter(self.model.id_chat == id_chat) \
                      .first()

                if q is not None:
                    stage = int(q.stage)
                    return stage
        
        with session.begin() as db:
            q = db.query(self.model) \
                  .filter(tblChats.id_chat==id_chat) \
                  .update({'stage': stage})


tbl_chats = CRUD_tblChats(tblChats)