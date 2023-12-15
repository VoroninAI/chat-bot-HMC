import uuid
from db.crud import tbl_counterdata, tbl_requests, tbl_mdvalues, tbl_messages
from libs.config import bot_config, Messages
from libs.utils import utils
from typing import Any
from telebot import types
from libs import logger
from libs.RK_requests.check_address import check_address
from libs.RK_requests.get_user_info import get_user_info


def counters_verification_form(id_user, id_home):
    logger.debug(f'Выбор счетчиков пользователем {id_user} по адресу {id_home=}')

    get_user_info(id_user, id_user, phone_number = None)

    is_address_correct, is_error_msg_sended = check_address(id_user, id_user)

    if is_error_msg_sended:
        return

    if not is_address_correct:
        address_keys = ['city', 'locality', 'street', 'building', 
                          'apartment', 'entrance', 'floor']
        address_fields = {}
        for key in address_keys:
            address_fields[key] = None
        
        tbl_requests.update_fields(bot_config.session, id_user, address_fields)

        text = Messages.incorrect_address.value + Messages.another_address.value
        bot_config.bot.send_message(id_user, text)

        utils.transition_into_node('город', id_user)
        return

    counters = tbl_counterdata.get_counters_by_home_id(bot_config.session, id_home)

    if len(counters) < 1:
        bot_config.bot.send_message(id_user, Messages.null_counters.value)
        return

    message_text = Messages.choose_counters.value
    buttons = []

    for index, counter in enumerate(counters):
        counter_text = str(index + 1) + ') '
        buttons.append(index + 1)

        for field in bot_config.counter_fields:
            if field in counter.keys() and \
               not counter[field] is None and counter[field] != '':

                counter_text +=  bot_config.fields_users_names[field] + ': ' + counter[field] + '\n'

        counter_text += '\n'
        message_text += counter_text

    keyboard = utils.make_markup_buttons(buttons, 'counters_')
    markup = types.InlineKeyboardMarkup(keyboard)  

    bot_config.bot.send_message(id_user, message_text, reply_markup=markup)


# def counters_verification_answer(call):
#     print('counters_verification_answer')
#     id_chat = call.message.chat.id
#     request_fields = tbl_requests.get_fields(bot_config.session,id_chat)
#     bot_config.bot.edit_message_reply_markup(chat_id=id_chat, message_id=call.message.id, reply_markup=None)

#     choice = call.data.split('_')[1]
#     choosen_count = int(choice) + 1
#     message_text = f'Выбран счетчик: {choosen_count}'
#     bot_config.bot.send_message(id_chat, message_text)

#     counters = tbl_counterdata.get_counters_by_home_id(bot_config.session, request_fields['id_homedata'])
#     counter = counters[int(choice)]
#     mdvalues = tbl_mdvalues.get_values(bot_config.session, counter['id_counterdata'])

#     if not 'counter_1' in request_fields.keys() or \
#         request_fields['counter_1'] is None or \
#         request_fields['counter_1'] == '':

#         counter['counter_1'] = None

#     counter['counter_2'] = 0.0 if len(mdvalues) < 2 else None
#     counter['counter_3'] = 0.0 if len(mdvalues) < 3 else None

#     tbl_requests.update_fields(bot_config.session, id_chat, counter)

#     node = bot_config.graph.get_node_by_name('question_counters_1')

#     tbl_messages.add(bot_config.session,
#                     id_chat = id_chat,
#                     tg_id_message = 1, 
#                     message_text = node.text, 
#                     last_button_id = node.id,
#                     time = datetime.now())

#     button_handler()

#     # utils.transition_into_node('question_counters_1', call.message.chat.id)