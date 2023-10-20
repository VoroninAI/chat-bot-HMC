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

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('do_choice_') or call.data == 'other_addr' or call.data.startswith('del_addr'))
        def address_verification(call)-> None:
            return self.check_address(call)
        
        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('do_del_'))
        def address_delete(call)-> None:
            return self.del_address_func(call)
        
        @self.bot.callback_query_handler(func=lambda call: call.data.startswith('counters_'))
        def counter_verification(call)-> None:
            self.check_counters(call)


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
        # print(f'Он ввел показания {message_text} и мы тут!')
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
        # print(chat_id, user_id)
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
                
                self.get_addresses_by_ID(user_id, message, cur_node)

                return
            
                # если результат None, значит у пользователя нет ни одного адреса в базе и его нужно отправить на сценарий заполнения адреса
                # if not result:
                #     pass
                # print("Закончили упражнение")
                
                
                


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

    def get_addresses_by_ID(self, user_id, message, node):
        """Получение адреса по id пользователя. 
        ID отправляется в базу, для него извлекаются все адреса проживания.
        Затем отправляется сообщение в чат бота со списком адресов.
        Args:
            user_id (int): id пользователя
        """
        list_of_address_for_user = tbl_homedata.get_addresses_for_user(utils.session,user_id)
        # print('Кол-во адресов для пользователя', len(list_of_address_for_user))
        if len(list_of_address_for_user) < 1:
            return None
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
        markup.add(types.InlineKeyboardButton(f"Удалить", callback_data='del_addr'))
        markup.add(types.InlineKeyboardButton(f"Другой", callback_data='other_addr'))

        tbl_messages.add(utils.session,
                        id_chat = message.chat.id,
                        tg_id_message = message.message_id, 
                        message_text = message_text,
                        last_button_id = node.id,
                        time = utils.message_datatime(message))
        
        self.bot.send_message(user_id, message_text, reply_markup=markup)
        return self.bot.register_next_step_handler(message, self.check_address)    

    def check_address(self, call):
        """
        Обработка адреса, выбранного пользователем для составления заявки
        Адрес сохраняется в таблицу requests
        Для этого адреса получаются списки счетчиков из таблицы Counterdata

        """
        
        if not hasattr(call, 'data'):
            
            if call.text == '/start':
                self.start(call)    
            else:
                self.message_handeler(call)
            return
        id_chat = call.message.chat.id
        user_id = call.from_user.id
        node = utils.graph.get_node_by_class_number(5)

        list_of_address_for_user = tbl_homedata.get_addresses_for_user(utils.session,id_chat)



        if call.data.startswith('do_choice_'):
            choice = call.data.split('_')[2]
            if choice:
                choosen_count=int(choice) + 1
                tbl_messages.add(utils.session,
                        id_chat = call.message.chat.id,
                        tg_id_message = call.message.message_id, 
                        message_text = f'вы выбрали адрес {choosen_count}',
                        last_button_id = node.id,
                        time = utils.message_datatime(call.message))
                
                utils.send_message(self.bot, id_chat, f'вы выбрали адрес {choosen_count}', [])
                
                dict_y = list_of_address_for_user[int(choice)]
                cur_req = tbl_requests.get_request_by_id_chat_not_json(utils.session,id_chat)

                part_address = ['floor','entrance','street','building','apartment', 'home_id']
                if cur_req:
                    for key in part_address:
                        if key in dict_y and key in cur_req:
                            cur_req[key] = dict_y[key]
                else:
                    cur_req = dict_y

                tbl_requests.set_ner(utils.session, id_chat, cur_req)
                self.counter_message(call, cur_req['home_id'])

                
        elif call.data.startswith('del_'):
            self.del_addr_message(call)
        elif call.data == 'other_addr':
            # заглушка
            pass

    def counter_message(self, call, home_id):
        list_of_counters_for_home_id = tbl_counterdata.get_counters_by_home_id(utils.session, home_id)
        user_id = call.from_user.id
        node = utils.graph.get_node_by_class_number(5)
        dict_counter = {}
        for index, count_dict in enumerate(list_of_counters_for_home_id):
            dict_counter[index] = 'Расположение: ' + str(count_dict['place']) + ', тип : ' + str(count_dict['type'])
        message_text = 'Выберите один из существующих счетчиков: '
        for key, value in enumerate(dict_counter):
            message_text+= f'\n {key+1}) {dict_counter[key]}.'
        
        markup = types.InlineKeyboardMarkup()
        counter_number = len(list_of_counters_for_home_id)
        for i in range(counter_number):
            markup.add(types.InlineKeyboardButton(f"{i+1}", callback_data=f'counters_{i}'))
        tbl_messages.add(utils.session,
                id_chat = call.message.chat.id,
                tg_id_message = call.message.message_id, 
                message_text = message_text,
                last_button_id = node.id,
                time = utils.message_datatime(call.message))
        self.bot.send_message(user_id, message_text, reply_markup=markup)
        self.bot.register_next_step_handler(call.message, self.check_counters)
        return
    
    def del_addr_message(self, call):
        """
        Отправка пользователю сообщения с кнопками об удалении адреса
        Нажатие на соответствующую копку будет обработано декаратором
        """
        id_chat = call.message.chat.id
        user_id = call.from_user.id
        node = utils.graph.get_node_by_class_number(5)
        list_of_address_for_user = tbl_homedata.get_addresses_for_user(utils.session,user_id)
        if len(list_of_address_for_user) < 1:
            return None
        dict_addresses = {}
        addr_number = len(list_of_address_for_user)
        for index, addr_dict in enumerate(list_of_address_for_user):
            
            dict_addresses[index] = 'Адрес: улица ' + str(addr_dict['street']) + ', дом ' + str(addr_dict['building']) \
            + ', квартира ' + str(addr_dict['apartment'])
        message_text = 'Выберите какой адрес удалить: '
        for key, value in enumerate(dict_addresses):
            message_text+= f'\n {key+1}) {dict_addresses[key]}.'
        # self.bot.send_message(self.bot,  user_id, message_text, [], 0, True)
        markup = types.InlineKeyboardMarkup()
        for i in range(addr_number):
            markup.add(types.InlineKeyboardButton(f"{i+1}", callback_data=f'do_del_{i}'))
        markup.add(types.InlineKeyboardButton(f"Отмена", callback_data='cancel_del_addr'))

        tbl_messages.add(utils.session,
                        id_chat = call.message.chat.id,
                        tg_id_message = call.message.message_id, 
                        message_text = message_text,
                        last_button_id = node.id,
                        time = utils.message_datatime(call.message))
        
        self.bot.send_message(user_id, message_text, reply_markup=markup)
        self.bot.register_callback_query_handler(call.message, self.del_address_func)
        return

    def del_address_func(self, call):
        """
        Делает адрес неактивым для пользователя (disable)
        Определяется по кнопке, какой адрес хочет удалить пользователь
        Получается id выбранного адреса, и по id в таблице homedata деактивируется адрес
        """
        id_chat = call.message.chat.id
        list_of_address_for_user = tbl_homedata.get_addresses_for_user(utils.session,id_chat)

        user_id = call.from_user.id
        node = utils.graph.get_node_by_class_number(5)
        if call.data.startswith('do_del_'):
            choice = call.data.split('_')[2]
            if choice:
                int_choice = int(choice)
                remove_home_id = list_of_address_for_user[int_choice]['home_id']
                is_deleted = tbl_homedata.delete_address_by_id(utils.session,remove_home_id)
                if is_deleted:
                    print('адрес удален')
                tbl_messages.add(utils.session,
                    id_chat=call.message.chat.id,
                    tg_id_message=call.message.message_id,
                    message_text=node.text,
                    last_button_id=node.id,
                    time=utils.message_datatime(call.message))
                utils.send_message(self.bot, id_chat, node.text, [])

    def check_counters(self, call):
        """
        Обработка счетчиков, которые выбрал пользователь для передачи показаний
        Сохранение в таблицу запросов данных о выбранном счетчике
        Переход в состояние получения показаний для  выбранного счетчика
        """
        if not hasattr(call, 'data'):
        
            if call.text == '/start':
                self.start(call)    
            else:
                self.message_handeler(call)
            return
        node = utils.graph.get_node_by_class_number(5)
        id_chat = call.message.chat.id
        cur_req = tbl_requests.get_request_by_id_chat_not_json(utils.session,id_chat)
        list_of_counters_for_home_id = tbl_counterdata.get_counters_by_home_id(utils.session, cur_req['home_id'])
        
        if call.data.startswith('counters_'):
            choice = call.data.split('_')[1]
            if choice:
            
                choosen_count=int(choice) + 1
                tbl_messages.add(utils.session,
                        id_chat = call.message.chat.id,
                        tg_id_message = call.message.message_id, 
                        message_text = f'вы выбрали {choosen_count} счетчик',
                        last_button_id = node.id,
                        time = utils.message_datatime(call.message))
                utils.send_message(self.bot, id_chat, f'вы выбрали {choosen_count} счетчик', [])
                dict_y = list_of_counters_for_home_id[int(choice)]
                cur_req = tbl_requests.get_request_by_id_chat_not_json(utils.session, id_chat)
                part_counter = ['counter_id','type','place']

                for key in part_counter:
                    cur_req[key] = dict_y[key]
                if cur_req['type'] == 'холодная':
                    name_node = 'question_enter_hot'
                if cur_req['type'] == 'горячая':
                    name_node = 'question_enter_cold'
                if cur_req['type'] == 'электро':
                    name_node = 'Электричство'
                node = utils.graph.get_node_by_name(name_node)
                tbl_requests.set_ner(utils.session, id_chat, cur_req)

                tbl_messages.add(utils.session,
                                id_chat=call.message.chat.id,
                                tg_id_message=call.message.message_id,
                                message_text=node.text,
                                last_button_id=node.id,
                                time=utils.message_datatime(call.message))

                utils.send_message(self.bot, id_chat, node.text, [])
                return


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
            if ner_dict['electricity'] == None  and ner_dict['cold_water'] == None and ner_dict['hot_water'] == None:
                all_filds_exists = False
                missing_fields.append('hot_water')
                missing_fields.append('cold_water')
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
        return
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
 
        # print(responses)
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