import enum
import json
from db.crud import tbl_users, tbl_chats
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL

from telebot import TeleBot
from rabbitmq import RabbitMQ
from .graph import Graph


class Buttons(enum.Enum):
    return_button = 'Назад'
    full_list_button = 'Полный список'
    end_button = 'END'
    intermediat_button = 'INTERMEDIAT'
    send_text_to_nn = 'Текст будет отправлен на обработку'
    output_full_list = 'Выведен полный список классов'


class BotConfig():
    def __init__(self):
        # self.bot = TeleBot('5803330055:AAFuXwyJZOaMIzGdbuR8GEgNtNeyDeFtAkY') # test_v1: t.me/test_1_house_bot
        self.bot = TeleBot('6229828030:AAFJuz2pXU7QTPQ21q9cw5vBczPqQ4zCSMI') # test_v2: t.me/test_jkx_v2_bot
        # self.bot = TeleBot('6637241843:AAGlsQ4DUPpsftadl62-7WWrBRlHICOhDT8') # test_v3: t.me/test_jkx_v3_bot
        self.verification_started = False

        self.rmq = RabbitMQ()
        self.rmq.try_to_establish_rabbitmq_connect()

        self.INF = 1000
        self.MAX_CNT_BUTTOMS_ON_KEYBOARD = 3

        self.start_node_id = 0
        self.graph = Graph()
        self.graph.make_graph_by_configs(["configs/classifier1.json", 
                                          "configs/personal_data1.json"])

        with open('configs/required_fields_by_class.json', encoding="utf-8") as f:
            self.required_fields = json.load(f)

        with open('configs/node_by_fields.json', encoding="utf-8") as f:
            self.node_by_field = json.load(f)
        
        with open('configs/fields_db_names.json', encoding="utf-8") as f:
            fields_names = json.load(f)
            self.fields_system_names = fields_names['system_names']
            self.fields_users_names = fields_names['user_names']

        url = URL.create(
            drivername="postgresql",
            username="postgres",
            password='postgres',
            port='5432',
<<<<<<< Updated upstream
<<<<<<< Updated upstream
            host="localhost",
=======
            host="172.20.6.160",
>>>>>>> Stashed changes
=======
            host="172.20.6.160",
>>>>>>> Stashed changes
            database="postgres"
        )
        engine = create_engine(url)
        self.session = sessionmaker(bind=engine)


bot_config = BotConfig()