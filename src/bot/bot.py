import sys
sys.path.insert(0, 'C:\\Users\\Professional\\Documents\\code\\chatbot\\src')

from telebot import types
from graph import Node
from db.crud import tbl_users, tbl_messages, tbl_chats, \
                    tbl_requests, tbl_homedata
from utils import utils
from libs.config import bot_config, Buttons


class Bot:
    def __init__(self):
        # # self.bot = TeleBot('5803330055:AAFuXwyJZOaMIzGdbuR8GEgNtNeyDeFtAkY') # test_v1
        # self.bot = TeleBot('6229828030:AAFJuz2pXU7QTPQ21q9cw5vBczPqQ4zCSMI') # test_v2
        # self.verification_started = False

        # self.rmq = RabbitMQ()
        # self.rmq.try_to_establish_rabbitmq_connect()

        @bot_config.bot.message_handler(commands=['start'])
        def start_handle(message: dict) -> None:
            self.start(message)
        
        @bot_config.bot.message_handler(commands=['about_company'])
        def about_company_handle(message: dict) -> None:
            self.about_company(message)

        @bot_config.bot.message_handler(commands=['help'])
        def help_handle(message: dict) -> None:
            self.help(message)
        
        @bot_config.bot.message_handler(commands=['cancel'])
        def cancel_handle(message: dict) -> None:
            self.cancel_verification_form(message)
        
        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['cancel_yes','cancel_no'])
        def cancel_verification_answer(call) -> None:
            self.cancel_verification_answer_handler(call)

        @bot_config.bot.message_handler(content_types=['text'])
        def get_message_handeler(message: dict) -> None:
            self.message_handeler(message)
        
        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['class_yes','class_no'])
        def text_class_verification_answer(call) -> None:
            self.text_class_verification_answer_handler(call)
        
        bot_config.bot.polling(none_stop=True, interval=0)


    def start(self, message : dict) -> None:
        """Обработка кнопки "start". Выводится приветственное 
        сообщение и кнопки с первым уровнем классификации.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        chat_id = message.chat.id
        user_id = message.from_user.id
        message_dt = utils.message_datatime(message)
        
        # chat_stage - 0 - номер сценария в графе
        self.add_new_user(user_id, chat_id, 0)

        # запоминаем, последнее сообщение - "start"
        tbl_messages.add(bot_config.session,
                         id_chat = chat_id, 
                         tg_id_message = message.message_id, 
                         message_text = message.text, 
                         last_button_id = bot_config.start_node_id,
                         time = message_dt)

        # получаем классы (кнопки) первого уровня
        start_node = bot_config.graph.get_node_by_id(bot_config.start_node_id)
        buttons = utils.make_buttons(start_node)

        utils.send_message(bot_config.bot, user_id, start_node.text, buttons, 
                          bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


    def add_new_user(self, user_id, chat_id, stage = None):
        # добавляем пользователя, если еще не добавляли
        tbl_users.add(bot_config.session, user_id)
        tbl_chats.add(bot_config.session, chat_id, user_id, 'IDLE', stage)


    def about_company(self, message : dict) -> None:
        """Обработка кнопки "about_company". Выводится информация 
        о работе управляющей компании.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """

        user_id = message.from_user.id
        text = 'время работы УК. \n Место работы УК'
        utils.send_message(bot_config.bot, user_id, text, [], bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


    def help(self, message : dict) -> None:
        """Обработка кнопки "help". Выводится иноформация 
        о доступных командах

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """

        user_id = message.from_user.id
        text = 'about_company - информация о работе УК\nstart - начать новый диалог\nhelp - информация о доступных командах'
        utils.send_message(bot_config.bot, user_id, text, [], bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


    def cancel_verification_form(self, message) -> None:
        """Вывод формы для подтверждения завершения диалога

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        user_id = message.from_user.id
        text = 'Диалог завершен'
        utils.send_message(bot_config.bot,  user_id, text, [], bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)

        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("Да", callback_data='cancel_yes'),
            types.InlineKeyboardButton("Нет", callback_data='cancel_no'))
        
        bot_config.bot.send_message(message.from_user.id, f'Вы действительно хотите завершить диалог?', reply_markup=markup)
        return bot_config.bot.register_next_step_handler(message, self.cancel_verification_answer_handler)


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
            tbl_requests.close_requests(bot_config.session, call.message.chat.id)
            self.start_after_verification(call, text)


        if call.data == 'cancel_no':
            last_button_id = tbl_messages.get_last_button_id(bot_config.session, call.message.chat.id)
            cur_node = bot_config.graph.get_node_by_id(last_button_id)
            buttons = utils.make_buttons(cur_node)
            text = 'продолжается заполнение заявки. ' + cur_node.text
            utils.send_message(bot_config.bot,  call.from_user.id, text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)
            return


    def message_handeler(self, message: dict) -> None:
        """Обработка сообщений

        Args:
            message (dict): объект сообщения
        """
        chat_id = message.chat.id
        user_id = message.from_user.id
        message.text = utils.clear_text(message.text)
        self.add_new_user(user_id, chat_id)

        cur_cnt_buttons_on_kb = bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD
        
        # находим состояние, в котором находился диалог ранее
        cur_node, cur_cnt_buttons_on_kb, last_button_id = utils.get_cur_node_by_text(message.text, chat_id)

        if last_button_id is None:
            last_button_id = bot_config.start_node_id

        parent_node = bot_config.graph.get_node_by_id(last_button_id)
        
        # ввод текстового ответа
        if cur_node is None:
            # ввод текста вне сценария по кнопкам
            if parent_node is None:
                self.text_handler(message, last_button_id, cur_cnt_buttons_on_kb)
                return
            else:
                cur_node = bot_config.graph.get_child_node(parent_node.id)

            # если вопрос из списка
            if message.text in parent_node.buttons:
                tbl_requests.subclass_append(bot_config.session, chat_id, message.text)
                cur_node = bot_config.graph.get_child_node(last_button_id)

            # пройден последний вопрос в сценарии, переход к следующему
            if parent_node.node_type == Buttons.end_button.value:
                utils.next_sheme(bot_config.bot, message, parent_node.id)
                return
        
        message_time = utils.message_datatime(message)
        self.button_handler(cur_node, cur_cnt_buttons_on_kb, user_id, message.text, message.id, message_time, chat_id)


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

        tbl_messages.add(bot_config.session, 
                         id_chat = chat_id, 
                         tg_id_message = message.message_id, 
                         message_text = message.text, 
                         last_button_id = last_button_id,
                         time = utils.message_datatime(message))

        self.neural_handler(message)

        # если было подтверждение класса, переходим в нужное состояние
        if self.verification_started:
            self.verification_started = False
            return

        # находим последнее состояние
        # и переходим в следующее
        child_node = bot_config.graph.get_child_node(last_button_id)
        
        # пришли в терминальную вершину,
        # переход к следующему сценарию
        if child_node is None:
            utils.next_sheme(bot_config.bot, message, last_button_id)
            return

        # находимся в середине сценария, 
        # продолжаем сценарий по кнопкам
        message_time = utils.message_datatime(message)
        self.button_handler(child_node, cur_cnt_buttons_on_kb, user_id, message_text, message.id, message_time, chat_id)


    def button_handler(self, cur_node, cur_cnt_buttons_on_kb, user_id, 
                       message_text, message_id, message_time, id_chat) -> None:
        """Обработка кнопок. 
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            cur_node (Node): вешина (состояние диалога), в котором находимся

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        tbl_messages.add(bot_config.session, 
                            id_chat = id_chat, 
                            tg_id_message = message_id, 
                            message_text = message_text, 
                            last_button_id = cur_node.id,
                            time = message_time)

        # if not cur_node.db_field_name is None:
            # TODO: запись в заявку данных 
            # tbl_requests.set_field(bot_config.session, cur_node.db_field_name, message_text)

        # вершина, которая не содержит кнопок, 
        # вместо этого список вопросов
        if cur_node.node_type == 'SKIP':
            # пропускаем эту вершину, переходим к списку вопросов
            cur_node = bot_config.graph.get_child_node(cur_node.id)
            tbl_messages.add(bot_config.session, 
                             id_chat = id_chat, 
                             tg_id_message = message_id, 
                             message_text = message_text, 
                             last_button_id = cur_node.id,
                             time = message_time)

        if not cur_node.class_number is None:
            tbl_requests.set_class(bot_config.session, id_chat, cur_node.class_number)
        
        # пропускаем вопросы, ответы на которые уже в БД
        if cur_node.input_type in ['phone_number', 'street', 'building', 'apartment', 'fullname']:
            
            while cur_node.input_type in ['phone_number', 'street', 'building', 'apartment', 'fullname'] \
                and utils.is_field_in_db(id_chat, cur_node.input_type):
                cur_node = bot_config.graph.get_child_node(cur_node.id)
            
            self.button_handler(cur_node, cur_cnt_buttons_on_kb, user_id,
                                message_text, message_id, message_time, id_chat)
            return
        
        # выводим следующий уровень классификации
        buttons = utils.make_buttons(cur_node)

        if cur_cnt_buttons_on_kb != bot_config.INF:
            message_text = cur_node.text
        else:
            # вывод полного списка кнопок
            message_text = Buttons.output_full_list.value
        
        add_return_button = True
        if cur_node.id == bot_config.start_node_id:
            add_return_button = False

        utils.send_message(bot_config.bot,  user_id, message_text, buttons, cur_cnt_buttons_on_kb, add_return_button)


    def check_request_display(self, message):
        """
        Вывод всех полей заявки, запрос у пользователя
        на подтверждение верности заполненых полей 
        с вариантами ответа “Да”/”Нет”. 
        Если “Да”, отправка в РосКвартал. 
        Если “Нет” предложить редактировать поля заявки.
        """

        # Получение указанных полей в заявке
        req_fields = tbl_requests.get_request_fields(self.session, message.chat.id)

        # Отправка сообщения с указанными полями заявки 
        # на подтверждение у пользователя: 
        # "Кореектно ли заполнены все поля?" ("Да"/"Нет")

        # markup
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("Да", callback_data='class_yes'),
            types.InlineKeyboardButton("Нет", callback_data='class_no'))

        # text
        reply_message = ''.join(list(map(lambda v: f"{v[0]} = {v[1]}\n" ,req_fields.items()))) + "\nКореектно ли заполнены все поля?"
    
        # send
        send_object = bot_config.bot.send_message(message.from_user.id, reply_message,
                              reply_markup=markup)
        bot_config.bot.register_next_step_handler(send_object, self.check_request_handler)


    def check_request_handler(self, call):        
        # Если ответ "Да", 
        # то подтверждаем у пользователя
        # отправку заявки
        if call.data == 'cancel_yes':
            self.request_confirm_display()

        # Если ответ  "Нет", 
        # то предложить форму с полями завки
        # на редактирование
        elif call.data == 'cancel_no':
            self.select_request_field_display(call)

        else: 
            # TODO
            raise KeyError


    def select_request_field_display(self, call):

        # markup: TODO
        btn_info = ... # достать из бд/графа названия полей
        markup = types.InlineKeyboardMarkup()
        markup.add(*[types.InlineKeyboardButton(btn_text, callback_data=btn_data) for btn_text, btn_data in btn_info.items()])

        # text
        reply_message = "Выберите поле для редактирования:"
        
        # send
        send_object = bot_config.bot.send_message(call.from_user.id, reply_message,
                              reply_markup=markup)
        bot_config.bot.register_next_step_handler(send_object, self.select_request_field_handler)   


    def select_request_field_handler(self, call):
        #TODO
        # вызвать метод для начала редактирования 
        # конкретного поля заявки
        pass


    def request_confirm_display(self, message):

        # markup
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("Да", callback_data='class_yes'),
            types.InlineKeyboardButton("Нет", callback_data='class_no'))

        # text
        reply_message = "Вы уверены, что хотите отправить заявку?"

        # send
        send_object = bot_config.bot.send_message(message.from_user.id, reply_message,
                              reply_markup=markup)
        bot_config.bot.register_next_step_handler(send_object, self.request_confirm_handler)   


    def request_confirm_handler(self, call):
        # Если ответ "Да", 
        # то отправляем заявку
        # в Росквартал
        if call.data == 'cancel_yes':
            self.send_request()

        # Если ответ  "Нет", 
        # то возвращаемся к состоянию
        # редактирования полей заявки
        elif call.data == 'cancel_no':
            self.check_request_display(call)
        else: 
            # TODO
            raise KeyError


    def send_request(self):
        """
        Отправка заявки в модуль управления данными.
        Вывод пользователю сообщения, от том что заявка отправлена,
        вывод номера заявки и предложения начать новый диалог.
        """

        # utils.get_empty_fields(class_, chat_id)
        # TODO: 
        print("Отправка заявки в росквартал")


    def neural_handler(self, message) -> None:
        """Интеллектуальная обработка текста.
        Отправка текста на классификацию и извлечение именнованных сущностей.
        Валидация именованных сущностей, запись их в БД.
        Сопоставление класса, полученного от нейросетевого модуля с вершиной графа, запись его в БД.
        В БД записываем состояние, чтобы потом можно было с него продолжить диалог.

        Args:
            message (dict): объект сообщения из телеграмма
        
        Returns:
            tuple(int, dict): 
        """
        print(f'neural_handler {message.text}')
        # Определяем/формируем набор запросов 
        # для нейросетевого модуля
        # requests = []

        # is_ner_needed = True
        # is_cls_needed = tbl_requests.get_request_class(bot_config.session, message.chat.id) is None

        # if is_ner_needed:
        #     ner_request = {'ticket_id': '0', 'cmd':'ner', 'params': {'text': message.text}}
        #     requests.append(ner_request)

        # if is_cls_needed:
        #     cls_request = {'ticket_id': '1', 'cmd':'cls', 'params': {'text': message.text}}
        #     requests.append(cls_request)

        # # Отправка сформированных запросов 
        # # в нейросетевой модуль
        # for cur_request in requests:
        #     self.rmq.publish_data(self.rmq.REQUEST_E_NAME,
        #                           self.rmq.NN_REQUEST_K_NAME,
        #                           json.dumps(cur_request))

        # # Получение ответов сформированные запросы
        # waiting_tickets = list(map(lambda v: v['ticket_id'], requests))
        # responses = []
        # for method, properties, body in self.rmq.channel.consume(
        #     self.rmq.RESPONSE_Q_NAME, auto_ack=False, exclusive=True):

        #     # Валидация 1: получен json-ответ
        #     formated_body = None
        #     try:
        #         formated_body = json.loads(body.decode('utf-8'))
        #         if type(formated_body) is not dict:
        #             raise TypeError
        #     except (json.JSONDecodeError, TypeError) as e:
        #         self.rmq.channel.acknowledge(method, 'nack', 
        #                                      {'multiple':False, 'requeue':False})

        #     # Валидация 2: в ответе присутствуют 
        #     # все обязательные поля
        #     expected_keys = set('ticket_id', 'service', 'cmd', 'params')
        #     if len(expected_keys.difference(set(formated_body.keys()))) > 0:
        #         self.rmq.channel.acknowledge(method, 'nack', 
        #                                      {'multiple':False, 'requeue':False})
            
        #     # Валидация 3: в ответе указан
        #     # ожидаемый тикет
        #     if formated_body['ticket_id'] not in waiting_tickets:
        #         self.rmq.channel.acknowledge(method, 'nack', 
        #                                      {'multiple':False, 'requeue':False})
                
        #     # Сохраняем валидный ответ
        #     self.rmq.channel.acknowledge(method, 'ack')
        #     responses.append(formated_body)
        #     waiting_tickets = list(filter(lambda v: not v == formated_body['ticket_id'],
        #                                   waiting_tickets))
            
        #     if not len(waiting_tickets):
        #         self.rmq.channel.stop_consuming()
        #         break

        # # TODO: выполнить необходимые операции
        # # над полученными данными из нейросетевого модуля
        # for cur_response in responses:
        #     if cur_request['cmd'] == 'cls':
        #         print(cur_request['cmd'])
        #     elif cur_request['cmd'] == 'ner':
        #         print(cur_request['cmd'])
 
        # print(responses)

        _class = 3

        # записать ner в БД
        # utils.fill_empty_fields(_class, message)

        # class_number = 3
        # node = bot_config.graph.get_node_by_class_number(class_number)
        # ner_json = json.dumps(d, ensure_ascii=False)
        # tbl_requests.set_ner(self.session, chat_id, ner_json)

        # class_ = 3
        # if_all_filds_exists, missing_fields = self.check_fields(class_, chat_id)

        node = bot_config.graph.get_node_by_class_number(_class)
        self.text_class_verification_form(message, node)

    
    def fill_empty_fields(self, _class, message):
        empty_fields = self.get_empty_fields(_class, message.chat.id)
        
        if empty_fields is None or len(empty_fields) == 0:
            # TODO: отправка заявки
            ...

        if _class == 5:
            request_fields = tbl_requests.get_request_by_id_chat(bot_config.session, message.chat.id)
            
            if request_fields is None or \
               'counter_type' not in request_fields or \
               request_fields['counter_type'] is None or \
               request_fields['counter_type'] == '':
                node_name = "Передача показаний"
            
            else:
                if request_fields['counter_type'] == 'Электричство':
                    # TODO: отправка заявки
                    ...
                
                if request_fields['counter_type'] == 'Холодная вода':
                    prefix = 'cold'
                elif request_fields['counter_type'] == 'Горячая вода':
                    prefix = 'hot'

                if request_fields['counter_place'] is None:
                    node_name = prefix + '_counter_place'
                elif request_fields['count'] is None:
                    node_name = prefix + '_count'
                else:
                    # TODO: отправка заявки
                    ...
              
                request_fields['counter_type'] 
                node_name = request_fields['counter_type'] 


        # переходим в состояние для заполнения первого поля 
        node_name = self.node_by_field[empty_fields[0]]
        cur_node, cur_cnt_buttons_on_kb, last_button_id = utils.get_cur_node_by_text(node_name, message.chat.id)
        message_time = utils.message_datatime(message)

        self.button_handler(self, cur_node, cur_cnt_buttons_on_kb, message.from_user.id, 
                            message.text, message.id, message_time, message.chat.id)


    def add_adress(self, chat_id):
        request_fields = tbl_requests.get_request_by_id_chat(bot_config.session, chat_id)
        user_id = tbl_chats.get_user_by_chat_id(chat_id)
        
        tbl_homedata.add(bot_config.session, 
                         request_fields['tag'], 
                         user_id,
                         request_fields['street'],
                         request_fields['building'],
                         request_fields['apartment'],
                         request_fields['entrance'],
                         request_fields['floor'])


    def text_class_verification_form(self, message: dict, node: Node) -> None:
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
        
        tbl_messages.add(bot_config.session,
                        id_chat = message.chat.id,
                        tg_id_message = message.message_id, 

                        message_text = node.class_name,
                        last_button_id = node.id,
                        time = utils.message_datatime(message))

        bot_config.bot.send_message(message.from_user.id, f'Вы хотите сообщить о проблеме класса: {node.class_name}?', reply_markup=markup)
        return bot_config.bot.register_next_step_handler(message, self.text_class_verification_answer_handler)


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
            node_id = tbl_messages.get_last_button_id(bot_config.session, id_chat)
            tbl_requests.set_class(bot_config.session, id_chat, node_id)

            # переходим в нужное состояние
            cur_node = bot_config.graph.get_node_by_id(node_id)
            user_id = tbl_chats.get_user_by_chat_id(bot_config.session, id_chat)
            message_time = utils.message_datatime(call.message)
            
            self.button_handler(cur_node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, 
                                user_id, cur_node.text, call.message.id, message_time, id_chat)

        if call.data == 'class_no':
            text = 'Не удалось распознать класс, выберете класс при помощи кнопок'
            self.start_after_verification(call, text)


    def start_after_verification(self, call, text):
        # переход в начальное состояние (/start)
        tbl_messages.add(bot_config.session,
                         id_chat = call.message.chat.id,
                         tg_id_message = call.message.message_id, 
                         message_text = '/start', 
                         last_button_id = bot_config.start_node_id,
                         time = utils.message_datatime(call.message))
            
        start_node = bot_config.graph.get_node_by_id(bot_config.start_node_id)
        buttons = utils.make_buttons(start_node)        
        utils.send_message(bot_config.bot, call.from_user.id, text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


bot = Bot()