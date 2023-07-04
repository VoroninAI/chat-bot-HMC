from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
from sqlalchemy import create_engine, Column, Integer, String, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

url = URL.create(
    drivername="postgresql",
    username="postgres",
    password='postgres',
    port='5433',
    host="localhost",
    database="postgres"
)

DeclarativeBase = declarative_base()

class User_info(DeclarativeBase):
    __tablename__ = 'user_information'

    id = Column(Integer, primary_key=True, autoincrement=True)
    # user_id = Column('user_id', Integer)
    last_buttom = Column('last_buttom', String)

    def __repr__(self):
        return "{}".format(self.user_id)


def main():
    #Создаем объект Engine, который будет использоваться объектами ниже для связи с БД
    engine = create_engine(url)
    #Метод create_all создает таблицы в БД, определенные с помощью  DeclarativeBase
    DeclarativeBase.metadata.create_all(engine)
    # Создаем фабрику для создания экземпляров Session. Для создания фабрики в аргументе 
    # bind передаем объект engine
    Session = sessionmaker(bind=engine)
    # Создаем объект сессии из вышесозданной фабрики  
    session = Session()

    # Создаем новую запись.
    new_post = User_info(last_buttom='start')
    
    # Добавляем запись
    session.add(new_post)
    
    #Благодаря этой строчке мы добавляем данные а таблицу
    session.commit()
    
    # #А теперь попробуем вывести все записи, которые есть в нашей таблице
    # for post in session.query(User_info):
    #     print(post)

if __name__ == "__main__":
    main()