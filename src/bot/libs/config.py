import enum
import json
from db.crud import tbl_users, tbl_chats
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
import pprint

from telebot import TeleBot
# from rabbitmq import RabbitMQ
from graph import Graph


class Buttons(enum.Enum):
    return_button = 'Назад'
    full_list_button = 'Полный список'
    end_button = 'END'
    intermediat_button = 'INTERMEDIAT'
    send_text_to_nn = 'Текст будет отправлен на обработку'
    output_full_list = 'Выведен полный список классов'


class BotConfig():
    def __init__(self):
        self.bot = TeleBot('5803330055:AAFuXwyJZOaMIzGdbuR8GEgNtNeyDeFtAkY') # test_v1
        # self.bot = TeleBot('6229828030:AAFJuz2pXU7QTPQ21q9cw5vBczPqQ4zCSMI') # test_v2
        self.verification_started = False

        # self.rmq = RabbitMQ()
        # self.rmq.try_to_establish_rabbitmq_connect()

        self.INF = 1000
        self.MAX_CNT_BUTTOMS_ON_KEYBOARD = 3

        self.start_node_id = 0
        self.graph = Graph()
        self.graph.make_graph_by_configs(["configs/classifier.json", 
                                          "configs/personal_data.json"])
        
        #pprint.pprint(self.graph.lst_nodes)

        with open('configs/required_fields_by_class.json', encoding="utf-8") as f:
            self.required_fields = json.load(f)

        with open('configs/node_by_fields.json', encoding="utf-8") as f:
            self.node_by_field = json.load(f)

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

    def add_new_user(self, user_id, chat_id, stage = None):
        # добавляем пользователя, если еще не добавляли
        tbl_users.add(bot_config.session, user_id)
        tbl_chats.add(bot_config.session, chat_id, user_id, 'IDLE', stage)
bot_config = BotConfig()