import sys
sys.path.insert(0, 'C:\\Users\\Professional\\Documents\\code\\chatbot\\src')


from telebot import types, TeleBot
from datetime import datetime
from make_graph import Graph, my_Node
import enum
import pprint

from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
from db.crud import tbl_users, tbl_messages, tbl_chats, tbl_requests
from db.models.enums import enumChatStatus


class Buttons(enum.Enum):
    return_button = 'Назад'
    full_list_button = 'Полный список'
    end_button = 'END'
    send_text_to_nn = 'Текст будет отправлен на обработку'
    output_full_list = 'Выведен полный список классов'


class Bot:
    def __init__(self):
        self.bot = TeleBot('5803330055:AAFuXwyJZOaMIzGdbuR8GEgNtNeyDeFtAkY')        
        self.graph = Graph()
        self.graph.make_graph_by_configs(["configs/classifier.json", 
                                          "configs/personal_data.json"])         
        self.INF = 1000
        self.MAX_CNT_BUTTOMS_ON_KEYBOARD = 3
        self.start_node_id = 0
        self.verification_started = False

        self.rmq = RabbitMQ()
        self.rmq.try_to_establish_rabbitmq_connect()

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


        @self.bot.message_handler(commands=['start'])
        def start_handle(message: dict) -> None:
            self.start(message)
        
        @self.bot.message_handler(commands=['about_company'])
        def about_company_handle(message: dict) -> None:
            self.about_company(message)

        @self.bot.message_handler(commands=['help'])
        def help_handle(message: dict) -> None:
            self.help(message)
        
        @self.bot.message_handler(commands=['cancel'])
        def cancel_handle(message: dict) -> None:
            self.cancel_verification_form(message)
        
        @self.bot.callback_query_handler(func=lambda call: call.data in ['cancel_yes','cancel_no'])
        def cancel_verification_answer(call) -> None:
            self.cancel_verification_answer_handler(call)

        @self.bot.message_handler(content_types=['text'])
        def get_message_handeler(message: dict) -> None:
            self.message_handeler(message)
        
        @self.bot.callback_query_handler(func=lambda call: call.data in ['class_yes','class_no'])
        def text_class_verification_answer(call) -> None:
            self.text_class_verification_answer_handler(call)
        
        self.bot.polling(none_stop=True, interval=0)


    def start(self, message : dict) -> None:
        """Обработка кнопки "start". Выводится приветственное 
        сообщение и кнопки с первым уровнем классификации.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        chat_id = message.chat.id
        user_id = message.from_user.id
        message_dt = self.message_datatime(message)

        self.add_new_user(user_id, chat_id)

        # запоминаем, последнее сообщение - "start"
        tbl_messages.add(self.session,
                         id_chat = chat_id, 
                         tg_id_message = message.message_id, 
                         message_text = message.text, 
                         last_button_id = self.start_node_id,
                         time = message_dt)

        # получаем классы (кнопки) первого уровня
        start_node = self.graph.get_node_by_id(self.start_node_id)
        buttons = self.make_buttons(start_node)

        self.send_message(user_id, start_node.text, buttons, 
                          self.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


    def add_new_user(self, user_id, chat_id):
        # добавляем пользователя, если еще не добавляли
        tbl_users.add(self.session, user_id)
        tbl_chats.add(self.session, chat_id, user_id, 'IDLE', 1)


    def about_company(self, message : dict) -> None:
        """Обработка кнопки "about_company". Выводится информация 
        о работе управляющей компании.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """

        user_id = message.from_user.id
        text = 'время работы УК. \n Место работы УК'
        self.send_message(user_id, text, [], self.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


    def help(self, message : dict) -> None:
        """Обработка кнопки "help". Выводится иноформация 
        о доступных командах

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """

        user_id = message.from_user.id
        text = 'about_company - информация о работе УК\nstart - начать новый диалог\nhelp - информация о доступных командах'
        self.send_message(user_id, text, [], self.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


    def cancel_verification_form(self, message) -> None:
        """Вывод формы для подтверждения завершения диалога

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        user_id = message.from_user.id
        text = 'Диалог завершен'
        self.send_message(user_id, text, [], self.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)

        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("Да", callback_data='cancel_yes'),
            types.InlineKeyboardButton("Нет", callback_data='cancel_no'))
        
        self.bot.send_message(message.from_user.id, f'Вы действительно хотите завершить диалог?', reply_markup=markup)
        return self.bot.register_next_step_handler(message, self.cancel_verification_answer_handler)


    def cancel_verification_answer_handler(self, call):
        if not hasattr(call, 'data'):
            if call.text == '/start':
                self.start(call)
            else:
                self.message_handeler(call)
            return

        if call.data == 'cancel_yes':
            text = 'Диалог завершен. Начало нового диалога'
            #TODO: добавить завершение заявки
            tbl_requests.close_requests(self.session, call.message.chat.id)
            self.start_after_verification(call, text)

        if call.data == 'cancel_no':
            last_button_id = tbl_messages.get_last_button_id(self.session, call.message.chat.id)
            cur_node = self.graph.get_node_by_id(last_button_id)
            buttons = self.make_buttons(cur_node)
            text = 'продолжается заполнение заявки. ' + cur_node.text
            self.send_message(call.from_user.id, text, buttons, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)
            return


    def message_handeler(self, message: dict) -> None:
        """Обработка сообщений

        Args:
            message (dict): объект сообщения
        """
        chat_id = message.chat.id
        user_id = message.from_user.id
        self.add_new_user(user_id, chat_id)

        cur_cnt_buttons_on_kb = self.MAX_CNT_BUTTOMS_ON_KEYBOARD
        message_text = message.text
        
        # находим состояние, в котором находился диалог ранее
        cur_node, cur_cnt_buttons_on_kb, last_button_id = self.get_cur_node_by_text(message_text, chat_id)

        if last_button_id is None:
            last_button_id = self.start_node_id
        
        # если был введен текст, а не выбрана кнопка
        if cur_node is None:
            self.text_handler(message, last_button_id, cur_cnt_buttons_on_kb)
            return 

        # если пришли в терминальную вершину,
        # переходим к следующему сценарию
        elif cur_node.node_type == Buttons.end_button.value:
            self.next_sheme(message)
            return
        
        message_time = self.message_datatime(message)
        self.button_handler(cur_node, cur_cnt_buttons_on_kb, user_id, message_text, message.id, message_time, chat_id)


    def text_handler(self, message, last_button_id, cur_cnt_buttons_on_kb) -> None:
        """Обработка текстовых сообщений. 
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            last_button_id (int): id последней нажатой кнопки

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        chat_id = message.chat.id
        user_id = message.from_user.id
        message_text = message.text

        tbl_messages.add(self.session, 
                         id_chat = chat_id, 
                         tg_id_message = message.message_id, 
                         message_text = message.text, 
                         last_button_id = last_button_id,
                         time = self.message_datatime(message))

        self.neural_handler(message)

        # если было подтверждение класса, переходим в нужное состояние
        if self.verification_started:
            self.verification_started = False
            return

        # находим последнее состояние
        # и переходим в следующее
        child_node = self.graph.get_child_node(last_button_id)
        
        # пришли в терминальную вершину,
        # переход к следующему сценарию
        if child_node is None:
            self.next_sheme(message)
            return

        # находимся в середине сценария, 
        # продолжаем сценарий по кнопкам
        message_time = self.message_datatime(message)
        self.button_handler(child_node, cur_cnt_buttons_on_kb, user_id, message_text, message.id, message_time, chat_id)


    def button_handler(self, cur_node, cur_cnt_buttons_on_kb, user_id, message_text, message_id, message_time, id_chat) -> None:
        """Обработка кнопок. 
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            cur_node (Node): вешина (состояние диалога), в котором находимся

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        # запоминаем последнее состояние диалога
        tbl_messages.add(self.session, 
                            id_chat = id_chat, 
                            tg_id_message = message_id, 
                            message_text = message_text, 
                            last_button_id = cur_node.id,
                            time = message_time)

        # вершина, которая не содержит кнопок, 
        # вместо этого список вопросов
        if cur_node.node_type == 'SKIP':
            # пропускаем эту вершину, переходим к списку вопросов
            cur_node = self.graph.get_child_node(cur_node.id)
            tbl_messages.add(self.session, 
                             id_chat = id_chat, 
                             tg_id_message = message_id, 
                             message_text = message_text, 
                             last_button_id = cur_node.id,
                             time = message_time)

        # выводим следующий уровень классификации
        buttons = self.make_buttons(cur_node)

        if cur_cnt_buttons_on_kb != self.INF:
            message_text = cur_node.text
        else:
            # вывод полного списка кнопок
            message_text = Buttons.output_full_list.value
        
        add_return_button = True
        if cur_node.id == self.start_node_id:
            add_return_button = False

        self.send_message(user_id, message_text, buttons, cur_cnt_buttons_on_kb, add_return_button)


    def next_sheme(self, message):
        """Переход к следующему сценарию. 
        Если все сценарии пройдены, переходим к отправке заявки.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        cnt_buttoms_on_kb = self.MAX_CNT_BUTTOMS_ON_KEYBOARD
        user_id = message.from_user.id 
        id_chat = message.chat.id
        new_start_node = self.graph.next_sheme()

        # прошли все сценарии, 
        # отправляем заявку в росквартал
        if new_start_node is None:
            cnt_buttoms_on_kb = 0
            self.send_message(user_id, 'Отправка заявки в росквартал', [], 0, False)
            ...
            # TODO: отправка заявки в росквартал
            return
        
        tbl_messages.add(self.session, 
                         id_chat = id_chat, 
                         tg_id_message = message.message_id, 
                         message_text = new_start_node.text,
                         last_button_id = new_start_node.id,
                         time = self.message_datatime(message))        

        # если находимся в вершине которую нужно пропустить 
        # (вершина со списком вопросов вместо кнопок),
        # переходим в следующую вершину
        if new_start_node.node_type == 'SKIP':
            new_start_node = self.graph.get_child_node(new_start_node.id)
            tbl_messages.add(self.session, 
                             id_chat = id_chat, 
                             tg_id_message = message.message_id, 
                             message_text = new_start_node.text,
                             last_button_id = new_start_node.id,
                             time = self.message_datatime(message)) 

        buttons = self.make_buttons(new_start_node)
        message_text = new_start_node.text

        self.send_message(user_id, message_text, buttons, cnt_buttoms_on_kb, True)


    def make_buttons(self, node: my_Node) -> list[str]:
        """Получение списка названий кнопок (подклассов)
        для конкретного состояния (вершины графа).

        Args:
            node (Node): вершина графа для которой 

            получаем кнопки (подклассы)

        Returns:
            list[str]: список названий кнопок
        """
        buttons = []
        
        if node.buttons is None:
            return buttons
        
        for button_name in node.buttons:
            buttons.append(button_name)
        return buttons


    def send_message(self, 
                     user_id: int, 
                     message_text: str, 
                     buttons: list[str],
                     cur_cnt_buttons_on_kb=3,
                     add_return_buttun=True) -> None:
        """Формирование итогового списка кнопок и 
        отправка его вместе с текстом сообщения.

        Args:
            user_id (int): идентификатор пользователя, 
            которому отправляем сообщение
            
            message_text (str): текст сообщения

            buttons (list[str]): полный список кнопок для отправки

            cur_cnt_buttons_on_kb (int, optional): количество кнопок 
            для вывода без учета "сопутствующих" кнопок. Defaults to 3.

            add_return_buttun (bool, optional): флаг, показывающий добавлять
            кнопку "Назад" или нет. Defaults to True.
        """
        # выводим кнопку "полный список", если она не была нажата 
        # и количество кнопок больше допустимого
        if cur_cnt_buttons_on_kb != self.INF and \
            cur_cnt_buttons_on_kb < len(buttons):

            # выводим только часть кнопок
            buttons = buttons[:cur_cnt_buttons_on_kb]
            # добавляем кнопку "полный список"
            buttons.append(Buttons.full_list_button.value)

        if add_return_buttun:
            buttons.append(Buttons.return_button.value)

        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(*buttons)

        self.bot.send_message(user_id, message_text, reply_markup=markup)


    def message_datatime(self, message: dict) -> datetime:
        """Преобразование даты и времени 
        сообщения к типу datetime

        Args:
            message (dict): объект сообщения

        Returns:
            datetime: дата и время сообщения в типе datetime
        """
        dt = datetime.fromtimestamp(message.date)
        return dt


    def get_cur_node_by_text(self, text: str, id_chat: int):
        """Поиск состояния (вершины графа) по тексту сообщения

        Args:
            text (str): текст сообщения

            user_id (int): идентификатор пользователя в телеграмме

        Returns:
            tuple(Node, int, int): вершина графа, 
            количество кнопок для вывода, id предыдушей кнопки
        """
        last_button_id = tbl_messages.get_last_button_id(self.session, id_chat)

        if text == 'Назад':
            # получаем id предыдущей кнопки
            parent_node = self.graph.get_node_by_id(last_button_id)
            
            # если до этого была выбрана терминальная вершина, 
            # то надо вернуться на два шага назад
            if parent_node.node_type == 'END':
                parent_node = self.graph.get_node_by_id(parent_node.parent_id)
                return parent_node, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
                
            # если дважды нажали кнопку "назад", last_button будет текущей кнопкой, 
            # надо дважды подняться по предкам
            if last_button_id == parent_node.id:
                parent_node = self.graph.get_node_by_id(parent_node.parent_id)
                return parent_node, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id

            # получаем объект предыдущей кнопки, 
            # если не находимся в кнопке start
            if parent_node.parent_id != -1:
                return parent_node, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
            
            cur_node = self.graph.get_node_by_id(self.start_node_id)
            return cur_node, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
        
        if text == 'Полный список':
            # получаем кнопку, которая была выбрана 
            # на предыдущем шаге
            return self.graph.get_node_by_id(last_button_id), self.INF, last_button_id

        # поиск вершины  в графе
        for _, node in self.graph.lst_nodes.items():
            if node.class_name == text:
                # запоминаем, какую кнопку выбрал пользователь
                return node, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
        
        return None, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id


    def check_request(self):
        """
        Вывод всех полей заявки, запрос у пользователя
        на подтверждение верности заполненых полей 
        с вариантами ответа “Да”/”Нет”. 
        Если “Да”, отправка в РосКвартал. 
        Если “Нет” предложить редактировать поля заявки.
        """
        ...

        # TODO: составление текста сообщения с полями заявки

        # TODO: отправка сообщение с заполнеными полями заявки 
        # на подтверждение у пользователя???????? 
        # Вопрос: "Кореектно ли заполнены все поля?"
        # С вариантами ответа "Да"/"Нет"

        # TODO: Если ответ "Да", return

        # TODO: Если "Нет", предложить кнопки с названиями полей, 
        # которые надо редактировать??????


    def send_request(self):
        """
        Отправка заявки в модуль управления данными.
        Вывод пользователю сообщения, от том что заявка отправлена,
        вывод номера заявки и предложения начать новый диалог.
        """
        ...

        # TODO: check_request

        # TODO: 
 

    def neural_handler(self, message) -> None:
        """Интеллектуальная обработка текста.
        Отправка текста на классификацию и извлечение именнованных сущностей.
        Валидация именованных сущностей, запись их в БД.
        Сопоставление класса, полученного от нейросетевого модуля с вершиной графа, запись его в БД.
        В БД записываем состояние, чтобы потом можно было с него продолжить диалог.

        Args:
            text (str): текст сообщения для классификации и NER
        
        Returns:
            tuple(int, dict): 
        """
        class_number = 3
        node = self.graph.get_node_by_class_number(class_number)
        
        # Определяем/формируем набор запросов 
        # для нейросетевого модуля
        requests = []

        #
        is_ner_needed = True
        is_cls_needed = tbl_requests.get_request_class(message.chat.id) is None

        if is_ner_needed:
            ner_request = json.dumps({'ticket_id': '0', 'cmd':'ner', 'params': {'text': message}})
            requests.append(ner_request)

        if is_cls_needed:
            cls_request = json.dumps({'ticket_id': '1', 'cmd':'cls', 'params': {'text': message}})
            requests.append(cls_request)

        # Отправка сформированных запросов 
        # в нейросетевой модуль
        for cur_request in requests:
            self.rmq.publish_data(self.rmq.REQUEST_E_NAME,
                                  self.rmq.NN_REQUEST_K_NAME,
                                  cur_request)

        
        # Получение ответов сформированные запросы
        waiting_tickets = list(map(lambda v: v['ticket_id'],requests))
        responses = []
        for method, properties, body in self.rmq.channel.consume(
            self.rmq.RESPONSE_Q_NAME, auto_ack=False, exclusive=True):

            # Валидация 1: получен json-ответ
            formated_body = None
            try:
                formated_body = json.loads(body.decode('utf-8'))
                if type(formated_body) is not dict:
                    raise TypeError
            except (json.JSONDecodeError, TypeError) as e:
                self.rmq.channel.acknowledge(method, 'nack', 
                                             {'multiple':False, 'requeue':False})

            # Валидация 2: в ответе присутствуют 
            # все обязательные поля
            expected_keys = set('ticket_id', 'service', 'cmd', 'params')
            if len(expected_keys.difference(set(formated_body.keys()))) > 0:
                self.rmq.channel.acknowledge(method, 'nack', 
                                             {'multiple':False, 'requeue':False})
            
            # Валидация 3: в ответе указан
            # ожидаемый тикет
            if formated_body['ticket_id'] not in waiting_tickets:
                self.rmq.channel.acknowledge(method, 'nack', 
                                             {'multiple':False, 'requeue':False})
                
            # Сохраняем валидный ответ
            self.rmq.channel.acknowledge(method, 'ack')
            responses.append(formated_body)
            waiting_tickets = list(filter(lambda v: not v == formated_body['ticket_id'],
                                          waiting_tickets))
            
            if not len(waiting_tickets):
                self.rmq.channel.stop_consuming()
                break


        # TODO: выполнить необходимые операции
        # над полученными данными из нейросетевого модуля
        for cur_response in responses:
            if cur_request['cmd'] == 'cls':
                pass
            elif cur_request['cmd'] == 'ner':
                pass
        
 
        # TODO: проверка совпадают ли теги именнованных сущностей с типом текста, 
        # если совпадают, то записываем в БД, иначе нет
        self.text_class_verification_form(message, node)


    def text_class_verification_form(self, message: dict, node: my_Node) -> None:
        """Вывод формы для подтверждения класса текста

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            node (Node): вершина для перехода
        """
        self.verification_started = True
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("Да", callback_data='class_yes'),
            types.InlineKeyboardButton("Нет", callback_data='class_no'))
        
        tbl_messages.add(self.session,
                        id_chat = message.chat.id,
                        tg_id_message = message.message_id, 
                        message_text = node.class_name,
                        last_button_id = node.id,
                        time = self.message_datatime(message))

        self.bot.send_message(message.from_user.id, f'Вы хотите сообщить о проблеме класса: {node.class_name}?', reply_markup=markup)
        return self.bot.register_next_step_handler(message, self.text_class_verification_answer_handler)


    def text_class_verification_answer_handler(self, call):
        if not hasattr(call, 'data'):
            if call.text == '/start':
                self.start(call)
            else:
                self.message_handeler(call)
            return

        id_chat = call.message.chat.id

        if call.data == 'class_yes':
            # получаем из БД класс для подтверждения
            node_id = tbl_messages.get_last_button_id(self.session, id_chat)
            tbl_requests.set_class(self.session, id_chat, node_id)

            # переходим в нужное состояние
            cur_node = self.graph.get_node_by_id(node_id)
            user_id = tbl_chats.get_user_by_chat_id(self.session, id_chat)
            message_time = self.message_datatime(call.message)
            
            self.button_handler(cur_node, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, 
                                user_id, cur_node.text, call.message.id, message_time, id_chat)

        if call.data == 'class_no':
            text = 'Не удалось распознать класс, выберете класс при помощи кнопок'
            self.start_after_verification(call, text)


    def start_after_verification(self, call, text):
        # переход в начальное состояние (/start)
        tbl_messages.add(self.session,
                         id_chat = call.message.chat.id,
                         tg_id_message = call.message.message_id, 
                         message_text = '/start', 
                         last_button_id = self.start_node_id,
                         time = self.message_datatime(call.message))
            
        start_node = self.graph.get_node_by_id(self.start_node_id)
        buttons = self.make_buttons(start_node)        
        self.send_message(call.from_user.id, text, buttons, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


bot = Bot()