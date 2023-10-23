from graph import Node
from telebot import types
from db.crud import tbl_users, tbl_messages, tbl_chats, tbl_requests, tbl_homedata, tbl_counterdata
from config import bot_config
from utils import utils


def class_verification_form(message: dict, node: Node) -> None:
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
    return bot_config.bot.register_next_step_handler(message, class_verification_answer)


def class_verification_answer(call):
    if not hasattr(call, 'data'):
        if call.text == '/start':
            self.command_start(call)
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


def addresses_verification_form(self, user_id, message, node):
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
    markup.add(types.InlineKeyboardButton(f"другой", callback_data='other_addr'))
    tbl_messages.add(utils.session,
                    id_chat = message.chat.id,
                    tg_id_message = message.message_id, 
                    message_text = message_text,
                    last_button_id = node.id,
                    time = utils.message_datatime(message))
    
    self.bot.send_message(user_id, message_text, reply_markup=markup)
    return self.bot.register_next_step_handler(message, self.address_verification_answer_handler)  


def address_verification_answer(self, call):
    if not hasattr(call, 'data'):
        if call.text == '/start':
            self.start(call)    
        else:
            self.message_handeler(call)
        return

    id_chat = call.message.chat.id
    list_of_address_for_user = tbl_homedata.get_addresses_for_user(utils.session,id_chat)

    user_id = call.from_user.id
    node = utils.graph.get_node_by_class_number(5)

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
            
            utils.send_message(id_chat, f'вы выбрали адрес {choosen_count}', [])
            
            dict_y = list_of_address_for_user[int(choice)]
            cur_req = tbl_requests.get_request_by_id_chat_not_json(utils.session,id_chat)

            part_address = ['floor','entrance','street','building','apartment', 'home_id']
            if cur_req:
                for key in part_address:
                    if key in dict_y and key in cur_req:
                        # print(key, value)
                        cur_req[key] = dict_y[key]
            else:
                cur_req = dict_y

            tbl_requests.set_ner(utils.session, id_chat, cur_req)
            list_of_counters_for_home_id = tbl_counterdata.get_counters_by_home_id(utils.session, cur_req['home_id'])
            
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
            # markup.add(types.InlineKeyboardButton(f"другой", callback_data='other_counter'))
            tbl_messages.add(utils.session,
                    id_chat = call.message.chat.id,
                    tg_id_message = call.message.message_id, 
                    message_text = message_text,
                    last_button_id = node.id,
                    time = utils.message_datatime(call.message))
            self.bot.send_message(user_id, message_text, reply_markup=markup)
            # print(message_text)
            self.bot.register_next_step_handler(call.message, self.check_counters)
        
    elif call.data == 'other_addr':
        # заглушка
        pass


def counters_verification_answer(self, call):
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
            utils.send_message(id_chat, f'вы выбрали {choosen_count} счетчик', [])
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
            # Send a message to the user asking for readings
            tbl_messages.add(utils.session,
                            id_chat=call.message.chat.id,
                            tg_id_message=call.message.message_id,
                            message_text=node.text,
                            last_button_id=node.id,
                            time=utils.message_datatime(call.message))

            utils.send_message(id_chat, node.text, [])
            return


def check_request_verification_form(user_id, chat_id):
    """
    Вывод всех полей заявки, запрос у пользователя
    на подтверждение верности заполненых полей 
    с вариантами ответа “Да”/”Нет”. 
    Если “Да”, отправка в РосКвартал. 
    Если “Нет” предложить редактировать поля заявки.
    """

    # Получение указанных полей в заявке
    req_fields = tbl_requests.get_request_fields(bot_config.session, 
                                                    user_id, 
                                                    chat_id)

    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Да", callback_data='correct_yes'),
        types.InlineKeyboardButton("Нет", callback_data='correct_no'))

    reply_message = ''.join(list(map(lambda v: f"{v[0]} = {v[1]}\n" ,req_fields.items()))) + \
                    "\nКорректно ли заполнены все поля?"

    utils.send_message(user_id, reply_message, reply_markup=markup)


def check_request_verification_answer(call) -> None:
    """Получение ответа от пользователя с подтверждением корректности
    введённых данных для формируемой заявки.

    Args:
        call (object): telegram-response body
    """

    user_id , chat_id = call.from_user.id, call.json['message']['chat']['id']

    # Если ответ "Да", 
    # то подтверждаем у пользователя
    # отправку заявки
    if call.data == 'correct_yes':
        send_request_verification_form(user_id , chat_id)

    # Если ответ  "Нет", 
    # то предложить форму с полями завки
    # на редактирование
    elif call.data == 'correct_no':
        select_request_field_display(user_id , chat_id, call)


def send_request_verification_form(user_id: int, chat_id: int) -> None:
    """Формирование и отправка сообщения в чат для пользователя
        с целью подтверждения отправки текущей заявки.

    Args:
        user_id (int): Идентификатор пользователя, с которым идёт 
                            взаимодействие через telegram-чат.
        chat_id (int): Идентификатор чата.
    """
    
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Да", callback_data='confirm_yes'),
        types.InlineKeyboardButton("Нет", callback_data='confirm_no'))

    reply_message = "Вы уверены, что хотите отправить заявку?"


    bot_config.bot.send_message(user_id, reply_message,
                            reply_markup=markup)


def select_request_field_display(user_id: int, 
                                chat_id: int, call=None) -> None:
    """Формирование и отправка сообщения в чат для пользователя 
    с кнопками для выбора конкретного поля текущей заявки на редактирование.

    Args:
        user_id (int): Идентификатор пользователя, с которым идёт 
                            взаимодействие через telegram-чат.
        chat_id (int): Идентификатор чата.
        call (object): telegram-response body
    """

    
    # переходим в нужное состояние
    cur_node = bot_config.graph.get_node_by_id(node_id)
    user_id = tbl_chats.get_user_by_chat_id(bot_config.session, id_chat)
    message_time = utils.message_datatime(call.message)

    # TODO
    # 1. Получить нужное состояние чата
    # 2. Составить список кнопок для их дальнейшего вывода

    # 1
    # tbl_messages.add(bot_config.session,
    #                     id_chat = chat_id,
    #                     tg_id_message = ..., # TODO
    #                     message_text = ..., # TODO
    #                     last_button_id = ..., # TODO
    #                     time = ...) # TODO

    markup = types.InlineKeyboardMarkup()
    btns_text = ['Улица', 'Номер дома', 'Номер квартиры', 'Подъезд', 'Этаж', "Фамилия", "Имя", "Отчество", "Номер телефона"]
    btns_data = ['street',"building",'apartment', 'entrance', 'first_name', 'last_name', 'surname', 'phone_number']
    markup.add(*[types.InlineKeyboardButton(text, callback_data=data) for text, data in zip(btns_text, btns_data)])

    reply_message = "Выберите поле для редактирования:"
    bot_config.bot.send_message(user_id, reply_message, reply_markup=markup) 


def request_confirm_verification_answer(call):
    """Получение ответа от пользователя 
    с подтверждением отправки текущей заявки в Росквартал.

    Args:
        call (object): telegram-response body
    """

    user_id, chat_id = call.from_user.id, call.json['message']['chat']['id']

    # Если ответ "Да", 
    # то отправляем заявку
    # в Росквартал
    if call.data == 'confirm_yes':
        send_request(user_id , chat_id)

    # Если ответ  "Нет", 
    # то возвращаемся к состоянию
    # редактирования полей заявки
    elif call.data == 'confirm_no':
        check_request_display(user_id , chat_id)