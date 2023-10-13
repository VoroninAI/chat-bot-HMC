from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
from models.base import DeclarativeBase
import sys
sys.path.insert(0, '/home/dzigen/Desktop/hcs_chatbot/chatbot/src/bot/db/models')
# from models.session_info import Session_info_tabel
# from models.message_history import Message_history_tabel

url = URL.create(
    drivername="postgresql",
    username="postgres",
    password='postgres',
    port='5433',
    host="localhost",
    database="postgres"
)

def main():
    #Создаем объект Engine, который будет использоваться объектами ниже для связи с БД
    engine = create_engine(url)
    #Метод create_all создает таблицы в БД, определенные с помощью  DeclarativeBase
    DeclarativeBase.metadata.create_all(engine)
    # Создаем фабрику для создания экземпляров Session. Для создания фабрики в аргументе 
    # bind передаем объект engine
    # Session = sessionmaker(bind=engine)
    # # Создаем объект сессии из вышесозданной фабрики  
    # session = Session()

if __name__ == "__main__":
    main()