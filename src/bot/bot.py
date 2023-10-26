import sys
sys.path.insert(0, 'C:\\Users\\Professional\\Documents\\code\\chatbot\\src')
sys.path.insert(0, r'C:\Users\User\Desktop\chatbot\chatbot\src')
sys.path.insert(0, r'/home/chatbot/code/chatbot/src')

from telebot import types
from db.crud import tbl_users, tbl_messages, tbl_chats, \
                    tbl_requests, tbl_homedata, tbl_counterdata
from libs.config import bot_config, Buttons
from libs import *


class Bot:
    def __init__(self):
        @bot_config.bot.message_handler(commands=['start'])
        def command_start_handle(message: dict) -> None:
            command_start(message)
        
        @bot_config.bot.message_handler(commands=['about_company'])
        def command_about_company_handle(message: dict) -> None:
            command_about_company(message)

        @bot_config.bot.message_handler(commands=['help'])
        def command_help_handle(message: dict) -> None:
            command_help(message)
        
        @bot_config.bot.message_handler(content_types=['text'])
        def text_message_handeler(message: dict) -> None:
            self.message_handeler(message)

        @bot_config.bot.message_handler(commands=['cancel'])
        def cancel_handle(message: dict) -> None:
            cancel_verification_form(message)
        
        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('do_choice_') or \
                                                                 call.data == 'other_addr')
        def address_verification_answer_handler(call)-> None:
            self.address_verification_answer(call)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('counters_'))
        def counter_verification_answer_handler(call)-> None:
            self.counters_verification_answer(call)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['cancel_yes','cancel_no'])
        def cancel_verification_answer_handler(call) -> None:
            cancel_verification_answer(call)
        
        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['class_yes','class_no'])
        def class_verification_answer_handler(call) -> None:
            class_verification_answer(call)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['correct_yes','correct_no'])
        def check_request_verification_answer_handler(call) -> None:
            check_request_verification_answer(call)

        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['confirm_yes','confirm_no'])
        def request_confirm__verification_answer_handler(call) -> None:
            request_confirm_verification_answer(call)
        
        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('edit_field_'))
        def edit_request_field_verification_answer_handler(call)-> None:
            edit_request_field_verification_answer(call)
        
        bot_config.bot.polling(none_stop=True, interval=0)


    def message_handeler(self, message: dict) -> None:
        """Обработка сообщений

        Args:
            message (dict): объект сообщения
        """
        
        print('message_handeler')
        chat_id = message.chat.id
        user_id = message.from_user.id
        message.text = utils.clear_text(message.text)
        utils.add_new_user(user_id, chat_id)

        cur_cnt_buttons_on_kb = bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD
        # находим состояние, в котором находился диалог ранее
        cur_node, cur_cnt_buttons_on_kb, last_button_id = utils.get_cur_node_by_text(message.text, chat_id)

        print(f'{cur_node=}')
        if last_button_id is None:
            last_button_id = bot_config.start_node_id

        parent_node = bot_config.graph.get_node_by_id(last_button_id)
        
        print(f'{parent_node=}')
        # ввод текстового ответа
        if cur_node is None:
            print('ok1')
            # ввод текста вне сценария по кнопкам
            if parent_node is None:
                print('ok2')
                self.text_handler(message, last_button_id, cur_cnt_buttons_on_kb)
                return
            else:
                cur_node = bot_config.graph.get_child_node(parent_node.id)
                print('ok3')
                if not cur_node is None:
                    print(f'{cur_node.class_name=}')

            # если вопрос из списка
            if message.text in parent_node.buttons:
                tbl_requests.subclass_append(bot_config.session, chat_id, message.text)
                cur_node = bot_config.graph.get_child_node(last_button_id)

            # пройден последний вопрос в сценарии, переход к следующему
            if parent_node.node_type == Buttons.end_button.value:
                utils.next_sheme(message, parent_node.id)
                return
        
        message_time = utils.message_datatime(message)
        self.button_handler(cur_node, cur_cnt_buttons_on_kb, user_id, message.text, message.id, message_time, chat_id, message)


    def text_handler(self, message, last_button_id, cur_cnt_buttons_on_kb) -> None:
        """Обработка текстовых сообщений. 
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            last_button_id (int): id последней нажатой кнопки

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        print('text_handler')
        chat_id = message.chat.id
        user_id = message.from_user.id
        message_text = message.text

        tbl_messages.add(bot_config.session, 
                         id_chat = chat_id, 
                         tg_id_message = message.message_id, 
                         message_text = message.text, 
                         last_button_id = last_button_id,
                         time = utils.message_datatime(message))

        neural_handler(message)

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
            utils.next_sheme(message, last_button_id)
            return

        # находимся в середине сценария, 
        # продолжаем сценарий по кнопкам
        message_time = utils.message_datatime(message)
        self.button_handler(child_node, cur_cnt_buttons_on_kb, user_id, message_text, message.id, message_time, chat_id, message)


    def button_handler(self, cur_node, cur_cnt_buttons_on_kb, 
                       user_id, message_text, message_id, 
                       message_time, id_chat, message = None) -> None:
        """Обработка кнопок. 
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            cur_node (Node): вешина (состояние диалога), в котором находимся

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        print('button_handler')
        tbl_messages.add(bot_config.session, 
                            id_chat = id_chat, 
                            tg_id_message = message_id, 
                            message_text = message_text, 
                            last_button_id = cur_node.id,
                            time = message_time)

        print(cur_node.db_field_name)
        if not cur_node.db_field_name is None:
            # TODO: запись в заявку данных 
            tbl_requests.set_fields(bot_config.session, user_id, id_chat, cur_node.db_field_name, message_text)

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
            # добавить проверку что в реквестах есть все необходимые поля с адресом (адрес уже есть)
        if cur_node.class_name == 'Передача показаний':
            answer = tbl_users.exists(bot_config.session, user_id)
            if answer:
                self.addresses_verification_form(user_id, message, cur_node)
                # cur_req = tbl_requests.get_request_by_id_chat_not_json(utils.session, id_chat)
                # #получение 
                # if cur_req:
                #     print(cur_req)
                #     if "горячая" == cur_req['type']:
                #         print('горячая')
                #         start_node = utils.get_cur_node_by_text('Введите показания:',id_chat)
                #     if "холодная" == cur_req['type']:
                #         print('холодная')
                #         start_node = utils.get_cur_node_by_text('Введите показания:',id_chat)
                #     if "электро" == cur_req['type']:
                #         print('электро')
                #         start_node = utils.get_cur_node_by_text('Введите показания:',id_chat)
                #     buttons = utils.make_buttons(start_node)  
                # else:
                #     buttons = []
                # print(start_node)
                # utils.send_message(self.bot, message.from_user.id, 'Введите показания: ', buttons, utils.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)
                return
            

                # print(stat)
                # self.get_counter_by_ID(user_id, message)
                # если результат None, значит у пользователя нет ни одного адреса в базе и его нужно отправить на сценарий заполнения адреса
                # if not result:
                #     pass
                # print("Закончили упражнение")
                

        if not cur_node.class_number is None:
            tbl_requests.set_class(bot_config.session, id_chat, cur_node.class_number)
        
        # пропускаем вопросы, ответы на которые уже в БД
        if cur_node.input_type in ['phone_number', 'street', 'building', 'apartment', 
                                    'entrance', 'floor', 'secondname', 'firstname', 'surname']:  
            
            is_node_changed = False
            while not cur_node is None and \
                  cur_node.input_type in ['phone_number', 'street', 'building', 'apartment', 
                                            'entrance', 'floor', 'secondname', 'firstname', 'surname'] and\
                  utils.is_field_in_db(id_chat, cur_node.input_type):
                
                cur_node = bot_config.graph.get_child_node(cur_node.id)
                is_node_changed = True
            
            if is_node_changed:
                # прошли все сценарии
                if cur_node is None:
                    send_request(user_id, id_chat)
                    # TODO: отправка заявки
                    return
                
                self.button_handler(cur_node, cur_cnt_buttons_on_kb, user_id,
                                    message_text, message_id, message_time, id_chat, message)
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

        utils.send_message(user_id, message_text, buttons, cur_cnt_buttons_on_kb, add_return_button)


    def check_fields(self, class_, chat_id) -> None:
        print('check_fields')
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


    def fill_empty_fields(self, _class, message):
        print('fill_empty_fields')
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
        print('add_adress')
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


    def addresses_verification_form(self, user_id, message, node):
        """Получение адреса по id пользователя. 
        ID отправляется в базу, для него извлекаются все адреса проживания.
        Затем отправляется сообщение в чат бота со списком адресов.
        Args:
            user_id (int): id пользователя
        """
        print('addresses_verification_form')
        list_of_address_for_user = tbl_homedata.get_addresses_for_user(bot_config.session, user_id)

        if len(list_of_address_for_user) < 1:
            # TODO: добавление адреса
            return None

        dict_addresses = {}
        addr_number = len(list_of_address_for_user)
        
        for index, addr_dict in enumerate(list_of_address_for_user):
            dict_addresses[index] = 'Адрес: улица ' + str(addr_dict['street']) + \
                                    ', дом '        + str(addr_dict['building']) + \
                                    ', квартира '   + str(addr_dict['apartment'])

        message_text = 'Выберите один из существующих адресов: '
        
        for key, value in enumerate(dict_addresses):
            message_text+= f'\n {key + 1}) {dict_addresses[key]}.'

        markup = types.InlineKeyboardMarkup()
        
        for i in range(addr_number):
            markup.add(types.InlineKeyboardButton(f"{i + 1}", callback_data=f'do_choice_{i}'))
        
        markup.add(types.InlineKeyboardButton(f"другой", callback_data='other_addr'))
        
        tbl_messages.add(bot_config.session,
                        id_chat = message.chat.id,
                        tg_id_message = message.message_id, 
                        message_text = message_text,
                        last_button_id = node.id,
                        time = utils.message_datatime(message))
        
        bot_config.bot.send_message(user_id, message_text, reply_markup=markup)
        return bot_config.bot.register_next_step_handler(message, self.address_verification_answer)


    def address_verification_answer(self, call):
        print('address_verification_answer')
        if not hasattr(call, 'data'):
            if call.text == '/start':
                # TODO: start вызывается не от call
                self.start(call)    
            else:
                # TODO: message_handeler вызывается не от call
                self.message_handeler(call)
            return

        id_chat = call.message.chat.id
        user_id = call.from_user.id
        address = tbl_homedata.get_addresses_for_user(
                                    bot_config.session, id_chat)

        if call.data.startswith('do_choice_'):
            addres_number = call.data.split('_')[2]

            if not addres_number:
                # TODO: как может возникнуть такой вариант?
                return
            
            message_text = f'вы выбрали адрес {int(addres_number) + 1}'

            tbl_messages.add(bot_config.session,
                             id_chat = call.message.chat.id,
                             tg_id_message = call.message.message_id, 
                             message_text = message_text,
                             last_button_id = node.id,
                             time = utils.message_datatime(call.message))
            
            utils.send_message(id_chat, message_text, [])
            
            choosen_address = address[int(addres_number)]
            # request_filds = tbl_requests.get_request_by_id_chat_not_json(bot_config.session, id_chat)
            # part_address = ['floor','entrance','street','building','apartment', 'home_id']

            # if request_filds:
            #     for key in part_address:
            #         if key in choosen_address and key in request_filds:
            #             request_filds[key] = choosen_address[key]
            # else:
            #     request_filds = choosen_address

            for field in choosen_address:
                tbl_requests.set_fields(bot_config.session, 
                                        id_chat, 
                                        user_id,
                                        field, 
                                        choosen_address[field])

            # tbl_requests.set_ner(bot_config.session, id_chat, request_filds)
            list_of_counters_for_home_id = tbl_counterdata.get_counters_by_home_id(
                                                                bot_config.session, 
                                                                choosen_address['home_id'])
            
            dict_counter = {}
            for index, count_dict in enumerate(list_of_counters_for_home_id):
                dict_counter[index] = 'Расположение: ' + str(count_dict['place']) + ', тип : ' + str(count_dict['type'])
            
            message_text = 'Выберите один из существующих счетчиков: '
            for key, value in enumerate(dict_counter):
                message_text += f'\n {key+1}) {dict_counter[key]}.'
            
            markup = types.InlineKeyboardMarkup()
            counter_number = len(list_of_counters_for_home_id)
            
            for i in range(counter_number):
                markup.add(types.InlineKeyboardButton(f"{i+1}", callback_data=f'counters_{i}'))
            
            node = bot_config.graph.get_node_by_class_number(5)

            tbl_messages.add(bot_config.session,
                    id_chat = call.message.chat.id,
                    tg_id_message = call.message.message_id, 
                    message_text = message_text,
                    last_button_id = node.id,
                    time = utils.message_datatime(call.message))
            
            bot_config.bot.send_message(user_id, message_text, reply_markup = markup)
            bot_config.bot.register_next_step_handler(call.message, self.counters_verification_answer)
            
        elif call.data == 'other_addr':
            # TODO: добавление нового адреса
            pass


    def counters_verification_answer(self, call):
        print('counters_verification_answer')
        if not hasattr(call, 'data'):
        
            if call.text == '/start':
                self.start(call)    
            else:
                self.message_handeler(call)
            return
        
        node = bot_config.graph.get_node_by_class_number(5)
        id_chat = call.message.chat.id
        cur_req = tbl_requests.get_request_by_id_chat_not_json(bot_config.session,id_chat)
        list_of_counters_for_home_id = tbl_counterdata.get_counters_by_home_id(bot_config.session, cur_req['home_id'])
        
        if not call.data.startswith('counters_'):
            return None

        choice = call.data.split('_')[1]
        if choice:
            choosen_count=int(choice) + 1
            tbl_messages.add(bot_config.session,
                    id_chat = call.message.chat.id,
                    tg_id_message = call.message.message_id, 
                    message_text = f'вы выбрали {choosen_count} счетчик',
                    last_button_id = node.id,
                    time = utils.message_datatime(call.message))
            utils.send_message(id_chat, f'вы выбрали {choosen_count} счетчик', [])
            dict_y = list_of_counters_for_home_id[int(choice)]
            cur_req = tbl_requests.get_request_by_id_chat_not_json(bot_config.session, id_chat)
            part_counter = ['counter_id','type','place']

            name_node = 'Передача показаний'
            # for key in part_counter:
            #     cur_req[key] = dict_y[key]
            # if cur_req['type'] == 'холодная':
            #     name_node = 'question_enter_hot'
            # if cur_req['type'] == 'горячая':
            #     name_node = 'question_enter_cold'
            # if cur_req['type'] == 'электро':
            #     name_node = 'Электричство'
            node = bot_config.graph.get_node_by_name(name_node)
            tbl_requests.set_ner(bot_config.session, id_chat, cur_req)
            # Send a message to the user asking for readings
            tbl_messages.add(bot_config.session,
                            id_chat=call.message.chat.id,
                            tg_id_message=call.message.message_id,
                            message_text=node.text,
                            last_button_id=node.id,
                            time=utils.message_datatime(call.message))

            utils.send_message(id_chat, node.text, [])

            # TODO: если нет ни одного счетчика, говорить, что нет счетчиков, выводить на старт


bot = Bot()