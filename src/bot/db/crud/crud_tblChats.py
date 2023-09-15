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
            user_id: int,
            status: enumChatStatus,
            stage: int
            ) -> None:
        
        chat_exists = self.exists(session, chat_id)

        if not chat_exists:
            # записываем новое сообщение в сессию
            with session.begin() as db:
                new_row = self.model(id_chat=chat_id, 
                                    user_id=user_id,
                                    status=status,
                                    stage=stage)
                db.add(new_row)

tbl_chats = CRUD_tblChats(tblChats)