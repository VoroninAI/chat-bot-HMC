from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from db_create import User_info_tabel


class DB:
    def __init__(self):
        self.DB_URL = URL.create(
            drivername="postgresql",
            username="postgres",
            password='postgres',
            port='5433',
            host="localhost",
            database="postgres"
        )
        try:
            self.session = self.connect()
        except:
            print('db connection failed')

    def connect(self):
        #Создаем объект Engine, который будет использоваться объектами ниже для связи с БД
        engine = create_engine(self.DB_URL)
        
        # Создаем фабрику для создания экземпляров Session. Для создания фабрики в аргументе 
        # bind передаем объект engine
        Session = sessionmaker(bind=engine)
        # Создаем объект сессии из вышесозданной фабрики  
        session = Session()
        return session


    def write_row(self, user_id, last_buttom):
        # Создаем новую запись.
        new_post = User_info_tabel(user_id = user_id, last_buttom=last_buttom)
        
        # Добавляем запись
        self.session.add(new_post)
        
        #Добавляем данные а таблицу
        self.session.commit()


    def update_last_buttom(self, user_id, new_buttom):
        self.session.query(User_info_tabel).\
        filter(User_info_tabel.user_id == user_id).\
        update({'last_buttom': new_buttom})
        self.session.commit()


    def get_last_buttom_id(self, user_id):
        stmt = self.session.query(User_info_tabel).filter(User_info_tabel.user_id == user_id).first()
        return int(stmt.last_buttom)

    def print_db(self) -> str:
        for row in self.session.query(User_info_tabel):
            print(row)
