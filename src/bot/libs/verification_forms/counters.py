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
