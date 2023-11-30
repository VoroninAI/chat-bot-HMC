from db.crud import *
from ..config import bot_config, Messages
from ..utils import utils
from telebot import types
from bot.libs import logger


def counters_verification_form(id_user, id_home):
    logger.debug(f'Выбор счетчиков пользователем {id_user} по адресу {id_home=}')
    counters = tbl_counterdata.get_counters(bot_config.session, id_home)

    if len(counters) < 1:
        logger.debug(f'Отсутствуют счетчики у пользователя {id_user} по адресу {id_home=}')
        message_text = Messages.null_counters.value
        bot_config.bot.send_message(id_user, message_text)
        return

    counter_fields = ['type_description', 'name', 'location']
    message_text = Messages.choose_counters.value
    buttons = []

    for index, counter in enumerate(counters):
        counter_text = str(index) + ') '
        buttons.append(index + 1)

        for field in counter_fields:
            if field in counter.keys() and \
               not counter[field] is None and counter[field] != '':
    
                counter_text +=  bot_config.fields_users_names[field] + ': ' + counter[field] + '\n'
        
        counter_text += '\n'
        message_text += counter_text

    keyboard = utils.make_markup_buttons(buttons, 'counters_')
    markup = types.InlineKeyboardMarkup(keyboard)  

    bot_config.bot.send_message(id_user, message_text, reply_markup=markup)


def counters_verification_answer(call):
    print('counters_verification_answer')
    id_chat = call.message.chat.id
    cur_req = tbl_requests.get_fields(bot_config.session,id_chat)

    if not call.data.startswith('counters_'):
        # TODO: сообщение об ошибке, возврат к предыдущему вопросу
        return None

    choice = call.data.split('_')[1]

    if not choice:
        # TODO: сообщение об ошибке, возврат к предыдущему вопросу
        return None

    choosen_count = int(choice) + 1
    node = bot_config.graph.get_node_by_class_number(5)
    message_text = f'вы выбрали {choosen_count} счетчик'
    bot_config.bot.send_message(id_chat, message_text)

    tbl_messages.add(bot_config.session,
            id_chat = call.message.chat.id,
            tg_id_message = call.message.message_id, 
            message_text = message_text,
            last_button_id = node.id,
            time = utils.message_datatime(call.message))

    counters = tbl_counterdata.get_counters(bot_config.session, cur_req['id_homedata'])
    counter = counters[int(choice)]
    # request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

    # for key, value in counter.items():
    #     request_fields[key] = value

    tbl_requests.update_fields(bot_config.session, id_chat, counter)

    from .check_request import check_request_verification_form
    check_request_verification_form(id_chat, id_chat)