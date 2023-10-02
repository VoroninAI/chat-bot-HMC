#import sys
#sys.path.insert(0, 'C:\\Users\\Professional\\Documents\\code\\chatbot\\src')

from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
from ..bot import tbl_users

#from ..bot.db.crud import tbl_users, tbl_messages, tbl_chats
#from ..bot.db.models.enums import enumChatStatus

class RK_Pipeline:
    def __init__(self) -> None:
        url = URL.create(
            drivername="postgresql",
            username="postgres",
            password='postgres',
            port='5433',
            host="localhost",
            database="postgres"
        )
        engine = create_engine(url)
        self.session = sessionmaker(bind=engine)


r = RK_Pipeline()