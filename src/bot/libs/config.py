import enum
import json
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL

from telebot import TeleBot
from rabbitmq import RabbitMQ
from libs.graph.graph import Graph
from libs.rk_stub import RK_Pipeline

class Buttons(enum.Enum):
    return_button = 'Назад'
    full_list_button = 'Полный список'
    end_button = 'END'
    intermediat_button = 'INTERMEDIAT'
    send_text_to_nn = 'Текст будет отправлен на обработку'
    output_full_list = 'Выведен полный список классов'
    counters_text = 'Передача показаний'
    counters_type = 'count'


class Messages(enum.Enum):
    start_command = '/start'
    new_dialog = 'Для начала нового диалога введите команду ' + start_command
    dispetcher = 'Для отправки заявки или передачи показаний обратитесь в управляющую компанию по номеру: +7900...\n\n'
    error_information = 'Информация об ошибке отправлена в РосКвартал.\n'
    error = 'При получении информации от управляющей компаниии возникла ошибка.\n' + \
            error_information + dispetcher + new_dialog
    bot_error = 'При работе бота возникла ошибка.' + error_information + dispetcher
    request_sended = 'Заявка успешно отправлена в управляющую компанию!'
    request_number = 'Номер заявки: '
    RK_phone_error = 'Ошибка валидации. Номер телефона заполнен некорректно'
    class_verification = 'Вы хотите сообщить о проблеме класса: '
    choose_address = 'Выберите один из существующих адресов:\n\n'
    coosen_address = 'Выбран адрес '
    incorrect_address = 'Данный адрес не относится к тестовой управляющей компаннии.\n'
    another_address = 'Введите другой адрес.'
    declarant = 'Заявитель: '
    check_request = 'Проверьте, все ли поля заявления заполнены верно:\n\n'
    subclass = "Краткое описание проблемы: "
    check_request_question = 'Все поля заполнены верно?'
    incorrect_phone_number = 'Номер телефона заполнен не корректно. Введите номер телефона в формате +79009009090.'
    start = 'Здравствуйте, это ЖКХ бот!\n\nДля начала работы с ботом необходимо указать свой номер телефона и ФИО.\n' + \
            'Для этого нажмите на кнопку \"Передать номер телефона\"'
    waiting_phone_check = 'Идет поиск информации о пользователе по номеру телефона. Подождите, пожалуйста.'
    buttons_error = 'Пожалуйста, выберите один из предложенных вариантов.'
    choose_counters = 'Выберите один из существующих счетчиков:\n\n'
    null_counters = 'К сожалению, по этому адресу отсутствуют счетчики.\n\n' + \
                    'Добавить счетчики может только управляющая компания.\n\n' + \
                    dispetcher + new_dialog
    send_request = 'Вы уверены, что хотите отправить заявку?'
    edit_field = 'Выберите поле, которое хотите отредактировать:'

# class Messages(enum.Enum):
#     start_command = '/start'
#     new_dialog = 'Для начала нового диалога введите команду ' + start_command
#     dispetcher = 'Для отправки заявки или передачи показаний обратитесь в управляющую компанию по номеру: +7900...\n\n'
#     error_information = 'Информация об ошибке отправлена в РосКвартал.\n'
#     error = 'При получении информации от управляющей компаниии возникла ошибка.\n' + \
#             error_information + dispetcher + new_dialog
#     bot_error = 'При работе бота возникла ошибка.' + error_information + dispetcher
#     request_sended = 'Заявка успешно отправлена в управляющую компанию!'
#     request_number = 'Номер заявки: '
#     RK_phone_error = 'Ошибка валидации. Номер телефона заполнен некорректно'
#     class_verification = 'Вы хотите сообщить о проблеме класса: '
#     choose_address = 'Выберите один из существующих адресов:\n\n'
#     coosen_address = 'Выбран адрес '
#     incorrect_address = 'Данный адрес не относится к тестовой управляющей компаннии.\n'
#     another_address = 'Введите другой адрес.'
#     declarant = 'Заявитель: '
#     check_request = 'Проверьте, все ли поля заявления заполнены верно:\n\n'
#     subclass = "Краткое описание проблемы: "
#     check_request_question = 'Все поля заполнены верно?'
#     incorrect_phone_number = 'Номер телефона заполнен не корректно. Введите номер телефона в формате +79009009090.'
#     start = 'Здравствуйте, это ЖКХ бот!\n\nДля начала работы с ботом необходимо указать свой номер телефона и ФИО.\n' + \
#             'Для этого нажмите на кнопку \"Передать номер телефона\"'
#     waiting_phone_check = 'Идет поиск информации о пользователе по номеру телефона. Подождите, пожалуйста.'
#     buttons_error = 'Пожалуйста, выберите один из предложенных вариантов.'
#     choose_counters = 'Выберите один из существующих счетчиков:\n\n'
#     null_counters = 'К сожалению, по этому адресу отсутствуют счетчики.\n\n' + \
#                     'Добавить счетчики может только управляющая компания.\n\n' + \
#                     dispetcher + new_dialog
#     send_request = 'Вы уверены, что хотите отправить заявку?'
#     edit_field = 'Выберите поле, которое хотите отредактировать:'



class BotConfig():
    def __init__(self):
        # self.bot = TeleBot('5803330055:AAFuXwyJZOaMIzGdbuR8GEgNtNeyDeFtAkY') # test_v1: t.me/test_1_house_bot
        # self.bot = TeleBot('6229828030:AAFJuz2pXU7QTPQ21q9cw5vBczPqQ4zCSMI') # test_v2: t.me/test_jkx_v2_bot
        self.bot = TeleBot('6637241843:AAGlsQ4DUPpsftadl62-7WWrBRlHICOhDT8') # test_v3: t.me/test_jkx_v3_bot
        self.verification_started = False

        self.rmq = RabbitMQ()
        self.rmq.try_to_establish_rabbitmq_connect()

        self.rk = RK_Pipeline()

        self.INF = 1000
        self.MAX_CNT_BUTTOMS_ON_KEYBOARD = 3

        self.start_node_id = 55
        self.graph = Graph()
        self.graph.make_graph_by_configs(["configs/personal_data.json",
                                          "configs/classifier.json",
                                          "configs/address.json"])

        #with open('/home/chatbot/nsemenov/chatbot_nsemenov/src/bot/configs/required_fields_by_class.json', encoding="utf-8") as f:
        with open('configs/required_fields_by_class.json', encoding="utf-8") as f:
            self.required_fields = json.load(f)

        #with open('/home/chatbot/nsemenov/chatbot_nsemenov/src/bot/configs/node_by_fields.json', encoding="utf-8") as f:
        with open('configs/node_by_fields.json', encoding="utf-8") as f:
            self.node_by_field = json.load(f)
        
        #with open('/home/chatbot/nsemenov/chatbot_nsemenov/src/bot/configs/fields_db_names.json', encoding="utf-8") as f:
        with open('configs/fields_db_names.json', encoding="utf-8") as f:
            fields_names = json.load(f)
            self.fields_system_names = fields_names['system_names']
            self.fields_users_names = fields_names['user_names']
            self.prefix = fields_names['prefix']

        with open('configs/counter_type.json', encoding="utf-8") as f:
            self.counter_type = json.load(f)
        
        self.address_fields = ['city', 'street', 'building', 'apartment', 'floor', 'entrance']
        self.counter_fields = ['type_description', 'name', 'location', 'current_value', 'count']
        self.name_fields = ['last_name', 'first_name', 'middle_name']
        self.edit_fields = ['city', 'street', 'building', 'apartment', 'floor', 'entrance', 'count', 'last_name', 'first_name', 'middle_name']

        url = URL.create(
            drivername="postgresql",
            username="postgres",
            password='postgres',
            port='5432',
            host="172.20.6.160",
            database="postgres"
        )
        engine = create_engine(url)
        self.session = sessionmaker(bind=engine)
        self.RK = RK_Pipeline()


bot_config = BotConfig()
