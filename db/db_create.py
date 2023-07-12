from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, ForeignKey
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


class User_info_tabel(DeclarativeBase):
    __tablename__ = 'user_info'

    user_id      = Column('user_id', Integer, primary_key=True)
    phone_number = Column('phone_number', String)
    last_name    = Column('last_name', String)
    first_name   = Column('first_name', String)
    surname      = Column('surname', String)
    street       = Column('street', String)
    house        = Column('house', String)
    apartment    = Column('apartment', Integer)
    floor        = Column('floor', Integer)
    entrance     = Column('entrance', Integer)

    def __repr__(self):
        return "(user_id={}, phone_number={}, last_name={}, \
            first_name={}, surname={}, street={}, house={}, \
            apartment={}, floor={}, entrance={})"\
            .format(self.user_id, self.phone_number, self.last_name,
                    self.first_name, self.surname, self.street, self.house,
                    self.apartment, self.floor, self.entrance)


class Session_info_tabel(DeclarativeBase):
    __tablename__ = 'session_info'

    session_id        = Column(Integer, primary_key=True, autoincrement=True)
    start_time        = Column('start_time', DateTime)
    last_message_time = Column('last_message_time', DateTime)
    is_end            = Column('is_end', Boolean)
    # last_message_id   = Column('last_message_id', Integer, ForeignKey(Message_history_tabel.message_id))
    user_id           = Column('user_id', Integer, ForeignKey(User_info_tabel.user_id))

    def __repr__(self):
        return "(session_id={}, last_message_time={}, is_end={}, user_id={})"\
            .format(self.session_id, self.start_time, self.last_message_time,
                    self.is_end, self.user_id)


class Message_history_tabel(DeclarativeBase):
    __tablename__ = 'message_history'

    message_id     = Column('message_id', Integer, primary_key=True)
    message_text   = Column('message', String)
    last_buttom_id = Column('last_buttom_id', Integer)
    time           = Column('time', String)
    session_id     = Column('session_id', Integer, ForeignKey(Session_info_tabel.session_id))
    street         = Column('street', String)
    house          = Column('house', String)
    entrance       = Column('entrance', String)
    floor          = Column('floor', String)
    apartment      = Column('apartment', Integer)
    person         = Column('person', Integer)
    words          = Column('words', Integer)

    def __repr__(self):
        return "{}".format(self.message_id)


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
    # new_post = User_info(last_buttom='start')
    
    # # Добавляем запись
    # session.add(new_post)
    
    # #Благодаря этой строчке мы добавляем данные а таблицу
    # session.commit()
    
    # #А теперь попробуем вывести все записи, которые есть в нашей таблице
    # for post in session.query(User_info):
    #     print(post)

if __name__ == "__main__":
    main()