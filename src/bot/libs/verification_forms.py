from graph import Node
from telebot import types
from db.crud import tbl_users, tbl_messages, tbl_chats, tbl_requests, tbl_homedata, tbl_counterdata
from .config import bot_config
from .utils import utils
from graph import Node
from telebot import types
from db.crud import tbl_users, tbl_messages, tbl_chats, tbl_requests, tbl_homedata, tbl_counterdata
from .config import bot_config
from .utils import utils
from .send_request import send_request_to_RK_module


def class_verification_form(message: dict, node: Node) -> None:
    """Вывод формы для подтверждения класса текста

    Args:
        message (dict): объект сообщения, полученный из телеграмма

        node (Node): вершина для перехода
    """
    print('class_verification_form')
    bot_config.verification_started = True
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
    # return bot_config.bot.register_next_step_handler(message, class_verification_answer)


def class_verification_answer(call):
    from .button_handler import button_handler

    print('class_verification_answer')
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
        id_user = tbl_chats.get_user_by_chat_id(bot_config.session, id_chat)
        message_time = utils.message_datatime(call.message)

        button_handler(cur_node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD,
                            id_user, cur_node.text, call.message.id, message_time, id_chat)

    if call.data == 'class_no':
        text = 'Не удалось распознать класс, выберете класс при помощи кнопок'
        start_after_verification(call, text)


def start_after_verification(call, text):
    print('start_after_verification')
    # переход в начальное состояние (/start)
    tbl_messages.add(bot_config.session,
                        id_chat = call.message.chat.id,
                        tg_id_message = call.message.message_id, 
                        message_text = '/start', 
                        last_button_id = bot_config.start_node_id,
                        time = utils.message_datatime(call.message))
        
    start_node = bot_config.graph.get_node_by_id(bot_config.start_node_id)
    buttons = utils.make_buttons(start_node)        
    utils.send_message(call.from_user.id, text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def counters_verification_answer(call):
    print('counters_verification_answer')
    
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
        node = bot_config.graph.get_node_by_name(name_node)
        tbl_requests.set_ner(bot_config.session, id_chat, cur_req)
        tbl_messages.add(bot_config.session,
                        id_chat=call.message.chat.id,
                        tg_id_message=call.message.message_id,
                        message_text=node.text,
                        last_button_id=node.id,
                        time=utils.message_datatime(call.message))

        utils.send_message(id_chat, node.text, [])

        # TODO: если нет ни одного счетчика, говорить, что нет счетчиков, выводить на старт


def addresses_verification_form(id_user, message, node):
    """Получение адреса по id пользователя. 
    ID отправляется в базу, для него извлекаются все адреса проживания.
    Затем отправляется сообщение в чат бота со списком адресов.
    Args:
        id_user (int): id пользователя
    """
    print('addresses_verification_form')
    list_of_address_for_user = tbl_homedata.get_addresses_for_user(bot_config.session, id_user)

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
    
    bot_config.bot.send_message(id_user, message_text, reply_markup=markup)


def address_verification_answer(call):
    print('address_verification_answer')
    id_chat = call.message.chat.id
    id_user = call.from_user.id
    address = tbl_homedata.get_addresses_for_user(
                                bot_config.session, id_chat)

    if call.data.startswith('do_choice_'):
        addres_number = call.data.split('_')[2]

        if not addres_number:
            # TODO: как может возникнуть такой вариант?
            return
        
        message_text = f'вы выбрали адрес {int(addres_number) + 1}'
        
        node = bot_config.graph.get_node_by_class_number(5)
        
        tbl_messages.add(bot_config.session,
                            id_chat = call.message.chat.id,
                            tg_id_message = call.message.message_id, 
                            message_text = message_text,
                            last_button_id = node.id,
                            time = utils.message_datatime(call.message))
        
        utils.send_message(id_chat, message_text, [])
        
        choosen_address = address[int(addres_number)]
        print(f'{choosen_address=}')

        for field in choosen_address:
            print(f'{field=}')
            tbl_requests.set_fields(bot_config.session, 
                                    id_chat, 
                                    id_user,
                                    field, 
                                    choosen_address[field])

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

        tbl_messages.add(bot_config.session,
                id_chat = call.message.chat.id,
                tg_id_message = call.message.message_id, 
                message_text = message_text,
                last_button_id = node.id,
                time = utils.message_datatime(call.message))
        
        bot_config.bot.send_message(id_user, message_text, reply_markup = markup)
        
    elif call.data == 'other_addr':
        # TODO: добавление нового адреса
        pass


def check_request_verification_form(id_user, chat_id) -> None:
    """
    Вывод всех полей заявки, запрос у пользователя
    на подтверждение верности заполненых полей 
    с вариантами ответа “Да”/”Нет”. 
    Если “Да”, отправка в РосКвартал. 
    Если “Нет” предложить редактировать поля заявки.
    """
    print('check_request_verification_form')
    request_text = ''
    
    request_fields = utils.get_all_request_fields(chat_id)
    
    for field in request_fields.keys():
        if field in bot_config.fields_users_names.keys() and \
            not request_fields[field] is None:

            request_text += bot_config.fields_users_names[field]
            field_text = str(request_fields[field])
            request_text += ': ' + field_text + '\n'
    
    request_text += 'Корректно ли заполнены все поля?'

    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Да", callback_data='correct_yes'),
        types.InlineKeyboardButton("Нет", callback_data='correct_no'))

    bot_config.bot.send_message(id_user, request_text, reply_markup=markup)


def check_request_verification_answer(call) -> None:
    """Получение ответа от пользователя с подтверждением корректности
    введённых данных для формируемой заявки.

    Args:
        call (object): telegram-response body
    """
    print('check_request_verification_answer')
    id_user , chat_id = call.from_user.id, call.json['message']['chat']['id']

    # Если ответ "Да", 
    # то подтверждаем у пользователя
    # отправку заявки
    if call.data == 'correct_yes':
        send_request_verification_form(id_user , chat_id)

    # Если ответ  "Нет", 
    # то предложить форму с полями завки
    # на редактирование
    elif call.data == 'correct_no':
        edit_request_field_verification_form(id_user , chat_id)


def send_request_verification_form(id_user: int, chat_id: int) -> None:
    """Формирование и отправка сообщения в чат для пользователя
        с целью подтверждения отправки текущей заявки.

    Args:
        id_user (int): Идентификатор пользователя, с которым идёт 
                            взаимодействие через telegram-чат.
        chat_id (int): Идентификатор чата.
    """
    print('send_request_verification_form')
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Да", callback_data='confirm_yes'),
        types.InlineKeyboardButton("Нет", callback_data='confirm_no'))

    reply_message = "Вы уверены, что хотите отправить заявку?"


    bot_config.bot.send_message(id_user, reply_message,
                            reply_markup=markup)


def edit_request_field_verification_form(id_user: int, chat_id: int) -> None:
    """Формирование и отправка сообщения в чат для пользователя 
    с кнопками для выбора конкретного поля текущей заявки на редактирование.

    Args:
        id_user (int): Идентификатор пользователя, с которым идёт 
                            взаимодействие через telegram-чат.
        chat_id (int): Идентификатор чата.
        call (object): telegram-response body
    """
    print('select_request_field_display')
    
    markup = types.InlineKeyboardMarkup()
    request_fields = utils.get_all_request_fields(chat_id)

    for field in request_fields:
        if field in bot_config.fields_users_names.keys() and \
            not request_fields[field] is None:

            markup.add(
                types.InlineKeyboardButton(bot_config.fields_users_names[field], 
                                            callback_data = 'edit_field_' + field))
    
    reply_message = "Выберите поле для редактирования:"
    bot_config.bot.send_message(id_user, reply_message, reply_markup=markup) 


def edit_request_field_verification_answer(call) -> None:
    print('edit_request_field_verification_answer')
    if not call.data.startswith('edit_field_'):
        return None
    
    field = call.data.split('_')[2]

    if field in ['counter_type', 'counter_place']:
        # TODO: выбор счетчика
        return

    node_name = bot_config.fields_system_names[field]
    node = bot_config.graph.get_node_by_name(node_name)

    tbl_messages.add(bot_config.session,
                    id_chat = call.message.chat.id,
                    tg_id_message = call.message.message_id, 
                    message_text = node_name, 
                    last_button_id = node.id,
                    time = utils.message_datatime(call.message))
    
    buttons = utils.make_buttons(node)

    utils.send_message(call.from_user.id, node.text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def edit_request_field_verification_answer(call) -> None:
    print('edit_request_field_verification_answer')
    if not call.data.startswith('edit_field_'):
        return None
    
    field = call.data.split('_')[2]

    if field in ['counter_type', 'counter_place']:
        # TODO: выбор счетчика
        return

    node_name = bot_config.fields_system_names[field]
    node = bot_config.graph.get_node_by_name(node_name)

    tbl_messages.add(bot_config.session,
                    id_chat = call.message.chat.id,
                    tg_id_message = call.message.message_id, 
                    message_text = node_name, 
                    last_button_id = node.id,
                    time = utils.message_datatime(call.message))
    
    buttons = utils.make_buttons(node)

    utils.send_message(call.from_user.id, node.text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


def request_confirm_verification_answer(call):
    """Получение ответа от пользователя 
    с подтверждением отправки текущей заявки в Росквартал.

    Args:
        call (object): telegram-response body
    """
    print('request_confirm_verification_answer')
    id_user, chat_id = call.from_user.id, call.json['message']['chat']['id']

    # Если ответ "Да", 
    # то отправляем заявку
    # в Росквартал
    if call.data == 'confirm_yes':
        send_request_to_RK_module(id_user , chat_id)

    # Если ответ  "Нет", 
    # то возвращаемся к состоянию
    # редактирования полей заявки
    elif call.data == 'confirm_no':
        check_request_verification_form(id_user , chat_id)


def send_request(id_user, chat_id):
    """
    Отправка заявки в модуль управления данными.
    Вывод пользователю сообщения, от том что заявка отправлена,
    вывод номера заявки и предложения начать новый диалог.
    """
    print('send_request')
    # utils.get_empty_fields(class_, chat_id)
    # TODO: 
    check_request_verification_form(id_user, chat_id)
