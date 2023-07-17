from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from db_create import User_info_tabel, Session_info_tabel, Message_history_tabel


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
            self.session = None
            raise Exception('db connection failed')

    def connect(self):
        #Создаем объект Engine, который будет использоваться 
        # объектами ниже для связи с БД
        engine = create_engine(self.DB_URL)
        
        # Создаем фабрику для создания экземпляров Session. 
        # Для создания фабрики в аргументе bind передаем объект engine
        Session = sessionmaker(bind=engine)
        # Создаем объект сессии из вышесозданной фабрики  
        session = Session()
        return session


    # def start_session(self, start_time : datetime, 
    #                   last_message_time : datetime, 
    #                   is_end : bool, 
    #                   user_id : int)  -> None:
    #     """Создание новой открытой сессии для пользователя.
    #     При этом все старые сессии закрываются.

    #     Args:
    #         start_time (datetime): время первого сообщения в сессии
    #         last_message_time (datetime): время последнего сообщения в сессии
    #         is_end (bool): флаг закрытия сессии
    #         user_id (int): идентификатор пользователя в телеграмме
    #     """

    #     # закрываем предыдущие открытые сессии
    #     self.close_user_sessions(user_id)

    #     # начинаем новую сессию
    #     new_row = Session_info_tabel(start_time=start_time, 
    #                                  last_message_time=last_message_time,
    #                                  is_end=is_end, 
    #                                  user_id=user_id)
    #     self.session.add(new_row)
    #     self.session.commit()

    
    # def close_user_sessions(self, user_id : int) -> None:
    #     """Закрываем все открытые сессии пользователя

    #     Args:
    #         user_id (int): идентификатор пользователя в телеграмме
    #     """
    #     self.session.query(Session_info_tabel) \
    #                 .filter(Session_info_tabel.user_id == user_id) \
    #                 .update({'is_end': True})
    #     self.session.commit()


    # def add_user(self, user_id : int) -> None:
    #     """Добавление записи о новом ползователе в БД.
    #     Если пользователь уже существует, данные не добавляются.

    #     Args:
    #         user_id (int): идентификатор пользователя в телеграмме
    #     """
    #     user_exists = self.session.query(User_info_tabel.user_id) \
    #                               .filter_by(user_id=user_id) \
    #                               .first() is not None
        
    #     # добавляем пользователя, если он еще не был добавлен
    #     if not user_exists:
    #         new_row = User_info_tabel(user_id=user_id)
    #         self.session.add(new_row)
    #         self.session.commit()


    # def write_message(self, 
    #                   user_id : int,
    #                   message_id : int, 
    #                   message_text : str, 
    #                   last_buttom_id : int,
    #                   time : datetime) -> None:
    #     """Добавление нового сообщения в историю сообщений пользователя,
    #     с привязкой к открытой сессии пользователя

    #     Args:
    #         user_id (int): идентификатор пользователя в телеграмме
    #         message_id (int): идентификатор сообщения в телеграмме
    #         message_text (str): текст сообщения
    #         last_buttom_id (int): id последней нажатой кнопки
    #         time (datetime): время сообщения
    #     """
    #     # находим id не закрытой сессии по пользователю
    #     session_id = self.get_user_open_session(user_id)
        
    #     # записываем новое сообщение в сессию
    #     new_row = Message_history_tabel(message_id=message_id, 
    #                                     message_text=message_text,
    #                                     last_buttom_id=last_buttom_id,
    #                                     time=time, 
    #                                     session_id=session_id)
    #     self.session.add(new_row)
    #     self.session.commit()


    # def get_user_open_session(self, user_id : int) -> int:
    #     """Получаем id открытой сессии пользователя.
    #     Предполагается, что такая сессия одна.

    #     Args:
    #         user_id (int): идентификатор пользователя в телеграмме

    #     Returns:
    #         int: id открытой сессии пользователя
    #     """
    #     session_id = self.session.query(Session_info_tabel) \
    #                         .filter(Session_info_tabel.user_id == user_id,
    #                                 Session_info_tabel.is_end  == False) \
    #                         .first() \
    #                         .session_id
    #     session_id = int(session_id)
    #     return session_id

    def write_row(self, user_id, last_buttom):
        # Создаем новую запись.
        new_post = User_info_tabel(user_id=user_id, last_buttom=last_buttom)
        
        # Добавляем запись
        self.session.add(new_post)
        
        #Добавляем данные а таблицу
        self.session.commit()


    def update_last_buttom(self, user_id, new_buttom):
        self.session.query(User_info_tabel).\
        filter(User_info_tabel.user_id == user_id).\
        update({'last_buttom': new_buttom})
        self.session.commit()


    def get_last_buttom_id(self, user_id : int) -> int:
        """Поиск id последней нажатой пользователем кнопки 
        в открытой сессии.

        Args:
            user_id (int): идентификатор пользователя в телеграмме

        Returns:
            int: id последней нажатой пользователем кнопки
        """
        session_id = self.get_user_open_session(user_id)

        last_buttom_id = self.session.query(Message_history_tabel) \
                                     .filter(Message_history_tabel.session_id == session_id) \
                                     .order_by(Message_history_tabel.time.desc()) \
                                     .first() \
                                     .last_buttom_id
        return int(last_buttom_id)


    def print_db(self) -> None:
        for row in self.session.query(User_info_tabel):
            print(row)
