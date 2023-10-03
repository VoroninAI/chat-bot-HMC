import sys
sys.path.insert(0, r'C:\Users\User\Desktop\chatbot\chatbot\src')
sys.path.insert(1, r'C:\Users\User\Desktop\chatbot\chatbot\src\bot\number_extractor')
import json
from telebot import types, TeleBot
from graph import Node

from db.crud import tbl_users, tbl_messages, tbl_chats, tbl_requests, tbl_homedata, tbl_counterdata
from utils import utils, Buttons
from rabbitmq import RabbitMQ


class Bot:
    def __init__(self):
        self.bot = TeleBot('5803330055:AAFuXwyJZOaMIzGdbuR8GEgNtNeyDeFtAkY')
        self.verification_started = False

        self.rmq = RabbitMQ()
        self.rmq.try_to_establish_rabbitmq_connect()

        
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

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('do_choice_') or call.data == 'other_addr')
        def address_verification(call)-> None:
            self.check_address(call)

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
        # print('start')
        chat_id = message.chat.id
        user_id = message.from_user.id
        message_dt = utils.message_datatime(message)

        self.add_new_user(user_id, chat_id)

        # запоминаем, последнее сообщение - "start"
        tbl_messages.add(utils.session,
                         id_chat = chat_id, 
                         tg_id_message = message.message_id, 
                         message_text = message.text, 
                         last_button_id = utils.start_node_id,
                         time = message_dt)

        # получаем классы (кнопки) первого уровня
        start_node = utils.graph.get_node_by_id(utils.start_node_id)
        buttons = utils.make_buttons(start_node)

        utils.send_message(self.bot, user_id, start_node.text, buttons, 
                          utils.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


    def add_new_user(self, user_id, chat_id):
        # добавляем пользователя, если еще не добавляли
        tbl_users.add(utils.session, user_id)
        # chat_stage - 0 - номер сценария в графе
        tbl_chats.add(utils.session, chat_id, user_id, 'IDLE', 0)


    def about_company(self, message : dict) -> None:
        """Обработка кнопки "about_company". Выводится информация 
        о работе управляющей компании.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """

        user_id = message.from_user.id
        text = 'время работы УК. \n Место работы УК'
        utils.send_message(self.bot, user_id, text, [], utils.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


    def help(self, message : dict) -> None:
        """Обработка кнопки "help". Выводится иноформация 
        о доступных командах

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """

        user_id = message.from_user.id
        text = 'about_company - информация о работе УК\nstart - начать новый диалог\nhelp - информация о доступных командах'
        utils.send_message(self.bot, user_id, text, [], utils.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


    def cancel_verification_form(self, message) -> None:
        """Вывод формы для подтверждения завершения диалога

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        user_id = message.from_user.id
        text = 'Диалог завершен'
        utils.send_message(self.bot,  user_id, text, [], utils.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)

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
            tbl_requests.close_requests(utils.session, call.message.chat.id)
            self.start_after_verification(call, text)


        if call.data == 'cancel_no':
            last_button_id = tbl_messages.get_last_button_id(utils.session, call.message.chat.id)
            cur_node = utils.graph.get_node_by_id(last_button_id)
            buttons = utils.make_buttons(cur_node)
            text = 'продолжается заполнение заявки. ' + cur_node.text
            utils.send_message(self.bot,  call.from_user.id, text, buttons, utils.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)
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

        cur_cnt_buttons_on_kb = utils.MAX_CNT_BUTTOMS_ON_KEYBOARD
        message_text = message.text
        
        # находим состояние, в котором находился диалог ранее
        cur_node, cur_cnt_buttons_on_kb, last_button_id = utils.get_cur_node_by_text(message_text, chat_id)

        if last_button_id is None:
            last_button_id = utils.start_node_id
        
        # если был введен текст, а не выбрана кнопка
        if cur_node is None:
            self.text_handler(message, last_button_id, cur_cnt_buttons_on_kb)
            return 

        # если пришли в терминальную вершину,
        # переходим к следующему сценарию
        elif cur_node.node_type == Buttons.end_button.value:
            utils.next_sheme(self.bot, message, cur_node.id)
            return
        
        message_time = utils.message_datatime(message)
        self.button_handler(cur_node, cur_cnt_buttons_on_kb, user_id, message_text, message.id, message_time, chat_id,message)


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

        tbl_messages.add(utils.session, 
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
        child_node = utils.graph.get_child_node(last_button_id)
        
        # пришли в терминальную вершину,
        # переход к следующему сценарию
        if child_node is None:
            utils.next_sheme(self.bot, message, last_button_id)
            return

        # находимся в середине сценария, 
        # продолжаем сценарий по кнопкам
        message_time = utils.message_datatime(message)
        self.button_handler(child_node, cur_cnt_buttons_on_kb, user_id, message_text, message.id, message_time, chat_id, message)


    def button_handler(self, cur_node, cur_cnt_buttons_on_kb, user_id, 
                       message_text, message_id, message_time, id_chat, message) -> None:
        """Обработка кнопок. 
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            cur_node (Node): вешина (состояние диалога), в котором находимся

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        # запоминаем последнее состояние диалога
        tbl_messages.add(utils.session, 
                            id_chat = id_chat, 
                            tg_id_message = message_id, 
                            message_text = message_text, 
                            last_button_id = cur_node.id,
                            time = message_time)

        # вершина, которая не содержит кнопок, 
        # вместо этого список вопросов
        if cur_node.node_type == 'SKIP':
            # пропускаем эту вершину, переходим к списку вопросов
            cur_node = utils.graph.get_child_node(cur_node.id)
            tbl_messages.add(utils.session, 
                             id_chat = id_chat, 
                             tg_id_message = message_id, 
                             message_text = message_text, 
                             last_button_id = cur_node.id,
                             time = message_time)
            # добавить проверку что в реквестах есть все необходимые поля с адресом (адрес уже есть)
        if cur_node.class_name == 'Передача показаний':
            answer = tbl_users.exists(utils.session, user_id)
            if answer:
                list_of_address_for_user = tbl_homedata.get_addresses_for_user(utils.session,user_id)
                #отправляем пользователю адреса, просим выбрать
                #Если выбрал, получаем список счетчиков для этого адреса
                dict_addresses = {}
                addr_number = len(list_of_address_for_user)
                for index, addr_dict in enumerate(list_of_address_for_user):
                    
                    dict_addresses[index] = 'Адрес: улица ' + str(addr_dict['street']) + ', дом ' + str(addr_dict['building']) \
                    + ', квартира ' + str(addr_dict['apartment'])
                message_text = 'Выберите один из существующих адресов: '
                for key, value in enumerate(dict_addresses):
                    message_text+= f'\n {key+1}) {dict_addresses[key]}.'
                # self.bot.send_message(self.bot,  user_id, message_text, [], 0, True)
                markup = types.InlineKeyboardMarkup()
                for i in range(addr_number):
                    markup.add(types.InlineKeyboardButton(f"{i+1}", callback_data=f'do_choice_{i}'))
                markup.add(types.InlineKeyboardButton(f"другой", callback_data='other_addr'))
                self.bot.send_message(user_id, message_text, reply_markup=markup)
                
                return self.bot.register_next_step_handler(message, self.check_address)
                
                


        if not cur_node.class_number is None:
            tbl_requests.set_class(utils.session, id_chat, cur_node.class_number)
        
        # пропускаем вопросы, ответы на которые уже в БД
        if cur_node.input_type in ['phone_number', 'street', 'building', 'apartment', 'fullname']:  
            
            while cur_node.input_type in ['phone_number', 'street', 'building', 'apartment', 'fullname'] \
                and utils.is_field_in_db(id_chat, cur_node.input_type):
                cur_node = utils.graph.get_child_node(cur_node.id)
            
            self.button_handler(cur_node, cur_cnt_buttons_on_kb, user_id,
                                message_text, message_id, message_time, id_chat)
            

            return
        
        # выводим следующий уровень классификации
        buttons = utils.make_buttons(cur_node)

        if cur_cnt_buttons_on_kb != utils.INF:
            message_text = cur_node.text
        else:
            # вывод полного списка кнопок
            message_text = Buttons.output_full_list.value
        
        add_return_button = True
        if cur_node.id == utils.start_node_id:
            add_return_button = False

        utils.send_message(self.bot,  user_id, message_text, buttons, cur_cnt_buttons_on_kb, add_return_button)


    def check_address(self, call):
            
            # print('перед ифом')
            if not hasattr(call, 'data'):
                
                if call.text == '/start':
                    self.start(call)    
                else:
                    self.message_handeler(call)
                return
            id_chat = call.message.chat.id
            user_id = call.message.from_user.id
            # print(user_id)
            if call.data.startswith('do_choice_'):
                choice = call.data.split('_')[2]
                if choice:
                    # print(f'вы выбрали адрес {choice}')
                    utils.send_message(self.bot, id_chat, f'вы выбрали адрес {choice}', [])
                    # utils.send_message(self.bot,  user_id, f'вы выбрали адрес {choice}', [], 0, False)
                    # Записать в реквест адрес 
                    # Тут нужно делать переход к выбору счетчика
                    # cur_node = utils.graph.get_node_by_class_number(5)
                    # self.button_handler(cur_node)
            elif call.data == 'other_addr':
                pass
                # print(f'Нужно добавить новый адрес')
                
            # print('после ифом')
           
            # if call.data == 'do_choise' :
            #     print('вы выбрали адрес')
            #     utils.send_message(self.bot,  user_id, 'Адрес выбран', [], 0, True)
                # получаем из БД класс для подтверждения
                # node_id = tbl_messages.get_last_button_id(utils.session, id_chat)
                # tbl_requests.set_class(utils.session, id_chat, node_id)

                # # переходим в нужное состояние
                # cur_node = utils.graph.get_node_by_id(node_id)
                
                # user_id = tbl_chats.get_user_by_chat_id(utils.session, id_chat)
                # message_time = utils.message_datatime(call.message)
                
                # self.button_handler(cur_node, utils.MAX_CNT_BUTTOMS_ON_KEYBOARD, 
                #                     user_id, cur_node.text, call.message.id, message_time, id_chat)

            # if call.data == 'other_addr':
            #     print('Другой адрес')
            #     utils.send_message(self.bot,  user_id, 'Укажите новый адрес:', [], 0, True)
            # print('Двидимо тут')
   
    
    def check_request(self, message):
        """
        Вывод всех полей заявки, запрос у пользователя
        на подтверждение верности заполненых полей 
        с вариантами ответа “Да”/”Нет”. 
        Если “Да”, отправка в РосКвартал. 
        Если “Нет” предложить редактировать поля заявки.
        """

        # Получение указанных полей в заявке
        req_fields = tbl_request.get_request_fields(self.session, message.chat.id)

        # Отправка сообщения с указанными полями заявки 
        # на подтверждение у пользователя: 
        # "Кореектно ли заполнены все поля?" ("Да"/"Нет")
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("Да", callback_data='class_yes'),
            types.InlineKeyboardButton("Нет", callback_data='class_no'))

        reply_message = ''.join(list(map(lambda v: f"{v[0]} = {v[1]}\n" ,req_fields.itmes()))) + "\nКореектно ли заполнены все поля?"
        send_object = self.bot.send_message(message.from_user.id, reply_message,
                              reply_markup=markup)

        self.bot.register_next_step_handler(send_object, self.verification_request_fields_handler)


    def verification_request_fields_handler(self, call):        
        if not hasattr(call, 'data'):
            if call.text == '/start':
                self.start(call)
            else:
                self.message_handeler(call)
            return
        
        # TODO: Если ответ "Да", send_request
        if call.data == 'cancel_yes':
            self.send_request()
        # TODO: Если "Нет", предложить кнопки с названиями полей, 
        # которые надо редактировать
        elif call.data == 'cancel_no':
            send_object = ...
            self.bot.register_next_step_handler(send_object, ...)                          
        else: 
            raise KeyError


    def send_request(self):
        """
        Отправка заявки в модуль управления данными.
        Вывод пользователю сообщения, от том что заявка отправлена,
        вывод номера заявки и предложения начать новый диалог.
        """
        ...

        # TODO: check_request

        # TODO: 


    def check_fields(self, class_, chat_id) -> None:
        ner_dict = tbl_requests.get_request_by_id_chat(self.session, chat_id)
        class_fields =  self.req_fields[str(class_)]
        all_filds_exists = True
        missing_fields = []

        if ner_dict is None:
            return class_fields
        
        if class_ == 5:
            for i in  class_fields[:-3]:
                if len(ner_dict[i]) < 1 or ner_dict[i] == None:
                    all_filds_exists = False
                    missing_fields.append(i)
            if ner_dict['water'] == None  and ner_dict['ox'] == None and ner_dict['electricity'] == None:
                all_filds_exists = False
                missing_fields.append('water')
                missing_fields.append('ox')
                missing_fields.append('electricity')
            return all_filds_exists, missing_fields
        
        for i in class_fields:
            if len(ner_dict[i]) < 1 or ner_dict[i] == None:
                all_filds_exists = False
                missing_fields.append(i)

        return all_filds_exists, missing_fields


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
        # print(f'neural_handler {message.text}')
        # Определяем/формируем набор запросов 
        # для нейросетевого модуля
        requests = []

        is_ner_needed = True
        is_cls_needed = tbl_requests.get_request_class(utils.session, message.chat.id) is None

        if is_ner_needed:
            ner_request = {'ticket_id': '0', 'cmd':'ner', 'params': {'text': message.text}}
            requests.append(ner_request)
        
        if is_cls_needed:
            cls_request = {'ticket_id': '1', 'cmd':'cls', 'params': {'text': message.text}}
            requests.append(cls_request)

        # Отправка сформированных запросов 
        # в нейросетевой модуль
        for cur_request in requests:
            self.rmq.publish_data(self.rmq.REQUEST_E_NAME,
                                  self.rmq.NN_REQUEST_K_NAME,
                                  json.dumps(cur_request))

        # Получение ответов сформированные запросы
        waiting_tickets = list(map(lambda v: v['ticket_id'], requests))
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
                print(cur_request['cmd'])
            elif cur_request['cmd'] == 'ner':
                print(cur_request['cmd'])
 
        print(responses)
        # class_number = 3
        # node = utils.graph.get_node_by_class_number(class_number)
        # ner_json = json.dumps(d, ensure_ascii=False)
        # tbl_requests.set_ner(self.session, chat_id, ner_json)

        # class_ = 3
        # if_all_filds_exists, missing_fields = self.check_fields(class_, chat_id)

        # node = self.graph.get_node_by_class_number(class_)
        # self.text_class_verification_form(message, node)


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
        
        tbl_messages.add(utils.session,
                        id_chat = message.chat.id,
                        tg_id_message = message.message_id, 
                        message_text = node.class_name,
                        last_button_id = node.id,
                        time = utils.message_datatime(message))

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
            node_id = tbl_messages.get_last_button_id(utils.session, id_chat)
            tbl_requests.set_class(utils.session, id_chat, node_id)

            # переходим в нужное состояние
            cur_node = utils.graph.get_node_by_id(node_id)
            
            user_id = tbl_chats.get_user_by_chat_id(utils.session, id_chat)
            message_time = utils.message_datatime(call.message)
            
            self.button_handler(cur_node, utils.MAX_CNT_BUTTOMS_ON_KEYBOARD, 
                                user_id, cur_node.text, call.message.id, message_time, id_chat)

        if call.data == 'class_no':
            text = 'Не удалось распознать класс, выберете класс при помощи кнопок'
            self.start_after_verification(call, text)


    def start_after_verification(self, call, text):
        # переход в начальное состояние (/start)
        tbl_messages.add(utils.session,
                         id_chat = call.message.chat.id,
                         tg_id_message = call.message.message_id, 
                         message_text = '/start', 
                         last_button_id = utils.start_node_id,
                         time = utils.message_datatime(call.message))
            
        start_node = utils.graph.get_node_by_id(utils.start_node_id)
        buttons = utils.make_buttons(start_node)        
        utils.send_message(self.bot, call.from_user.id, text, buttons, utils.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


bot = Bot()