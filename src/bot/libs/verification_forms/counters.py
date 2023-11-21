from db.crud import *
from ..config import bot_config
from ..quick_commands import command_start
from ..utils import utils
from telebot import types


def counters_verification_form(id_user, id_home, message, node = None):

    counters_list = tbl_counterdata.get_counters_by_home_id(bot_config.session, id_home)

    if len(counters_list) < 1:
        message_text = 'К сожалению, по этому адресу отсутствуют счетчики.\n\n' + \
                        'Добавить счетчики может только управляющая компания.\n\n' + \
                        'Для передачи показаний обратитесь в управляющую компанию по номеру: +7900...'
        bot_config.bot.send_message(id_user, message_text)
        message.from_user.id = id_user
        message.chat.id = id_user
        command_start(message)
        return

    counters = {}
    for index, count_dict in enumerate(counters_list):
        counters[index] = 'Расположение: ' + str(count_dict['location']) + \
                          ', тип : ' +       str(count_dict['counter_type'])
    
    message_text = 'Выберите один из существующих счетчиков: '
    for key in counters.keys():
        message_text += f'\n {key+1}) {counters[key]}.'
    
    markup = types.InlineKeyboardMarkup()

    counter_number = len(counters_list)
    for i in range(counter_number):
        markup.add(types.InlineKeyboardButton(f"{i + 1}", callback_data = f'counters_{i}'))

    bot_config.bot.send_message(id_user, message_text, reply_markup=markup)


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