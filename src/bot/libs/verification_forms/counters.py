from db.crud import *
from ..config import bot_config
from ..utils import utils
from telebot import types


def counters_verification_form(id_user, id_home, message, node = None):

    counters_list = tbl_counterdata.get_counters_by_home_id(bot_config.session, id_home)

    if len(counters_list) < 1:
        message_text =  'К сожалению, по этому адресу отсутствуют счетчики.\n\n' + \
                        'Добавить счетчики может только управляющая компания.\n\n' + \
                        'Для передачи показаний обратитесь в управляющую компанию по номеру: +7900...\n\n' + \
                        'Для начала нового диалога введите команду /start.'
        bot_config.bot.send_message(id_user, message_text)
        return

    counters = {}
    for index, count_dict in enumerate(counters_list):
        if str(count_dict['counter_type']) == 'COLD_WATER':
            type_counter_current = 'Холодная вода'
        if str(count_dict['counter_type']) == 'HOT_WATER':
            type_counter_current = 'Горячая вода'
        if str(count_dict['counter_type']) == 'ELECTRICITY':
            type_counter_current = 'Электричество'

        location_counter_current = ''
        if count_dict['location'] is None:
            location_counter_current = ''
        else: 
            location_counter_current = 'Расположение: ' + str(count_dict['location']) + ', '
        counters[index] = location_counter_current + \
                          'Тип : ' +       type_counter_current
    
    message_text = 'Выберите один из существующих счетчиков: '
    for key in counters.keys():
        message_text += f'\n {key + 1}) {counters[key]}.'
    
    # markup = types.InlineKeyboardMarkup()
    tree_in_row = 0
    _list = []
    keyboard = []
    # print(addr_number)
    counter_number = len(counters_list)
    for i in range(counter_number):
        print(counter_number)
        if tree_in_row < 2:         
           _list.append(types.InlineKeyboardButton(f"{i + 1}", callback_data = f'counters_{i}'))
           tree_in_row += 1
        else: 
            #создаем новую строку, чтобы потом добавлять в нее кнопки
            tree_in_row = 0
            keyboard.append(_list)
            _list = []
            _list.append(types.InlineKeyboardButton(f"{i + 1}", callback_data = f'counters_{i}'))
            tree_in_row += 1
        if i == counter_number-1:
            keyboard.append(_list)

    _list = []
    # _list.append(types.InlineKeyboardButton(f"Отмена", callback_data='cancel_del_addr'))
    keyboard.append(_list)
    reply_markup = types.InlineKeyboardMarkup(keyboard)
    # for i in range(counter_number):
    #     markup.add(types.InlineKeyboardButton(f"{i + 1}", callback_data = f'counters_{i}'))

    bot_config.bot.send_message(id_user, message_text, reply_markup=reply_markup)


def counters_verification_answer(call):
    print('counters_verification_answer')
    id_chat = call.message.chat.id
    cur_req = tbl_requests.get_fields(bot_config.session,id_chat)
    counters_lst = tbl_counterdata.get_counters_by_home_id(bot_config.session, cur_req['id_homedata'])

    if not call.data.startswith('counters_'):
        # TODO: сообщение об ошибке, возврат к предыдущему вопросу
        return None

    choice = call.data.split('_')[1]

    if choice:
        choosen_count = int(choice) + 1
        node = bot_config.graph.get_node_by_class_number(5)
        message_text = f'вы выбрали {choosen_count} счетчик'

        tbl_messages.add(bot_config.session,
                id_chat = call.message.chat.id,
                tg_id_message = call.message.message_id, 
                message_text = message_text,
                last_button_id = node.id,
                time = utils.message_datatime(call.message))

        utils.send_message(id_chat, message_text, [])

        counters = counters_lst[int(choice)]
        request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

        for key, value in counters.items():
            request_fields[key] = value

        tbl_requests.update_fields(bot_config.session, id_chat, request_fields)

        if node.db_field_name in request_fields.keys() and \
            not request_fields[node.db_field_name] is None and \
            request_fields[node.db_field_name] != '':

            from .check_request import check_request_verification_form
            check_request_verification_form(id_chat, id_chat)
            return

        tbl_messages.add(bot_config.session,
                        id_chat = call.message.chat.id,
                        tg_id_message = call.message.message_id,
                        message_text = node.text,
                        last_button_id = node.id,
                        time = utils.message_datatime(call.message))

        utils.send_message(id_chat, node.text, [])