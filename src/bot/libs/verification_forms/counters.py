from db.crud import *
from ..config import bot_config
from ..utils import utils
from telebot import types


def counters_verification_form(id_user, id_home, message, node):
    counters_list = tbl_counterdata.get_counters_by_home_id(bot_config.session, id_home)

    counters = {}
    for index, count_dict in enumerate(counters_list):
        counters[index] = 'Расположение: ' + str(count_dict['place']) + \
                          ', тип : ' +       str(count_dict['type'])
    
    # TODO: если нет ни одного счетчика, говорить, что нет счетчиков, выводить на старт
    message_text = 'Выберите один из существующих счетчиков: '
    for key in counters.keys():
        message_text += f'\n {key+1}) {counters[key]}.'
    
    markup = types.InlineKeyboardMarkup()

    counter_number = len(counters_list)
    for i in range(counter_number):
        markup.add(types.InlineKeyboardButton(f"{i + 1}", callback_data = f'counters_{i}'))
    
    tbl_messages.add(bot_config.session,
            id_chat = message.chat.id,
            tg_id_message = message.message_id, 
            message_text = message_text,
            last_button_id = node.id,
            time = utils.message_datatime(message))

    bot_config.bot.send_message(id_user, message_text, reply_markup=markup)


def counters_verification_answer(call):
    print('counters_verification_answer')
    id_chat = call.message.chat.id
    
    if not call.data.startswith('counters_'):
        # TODO: сообщение об ошибке, возврат к предыдущему вопросу
        return None

    choice = call.data.split('_')[1]

    if choice:
        choosen_count = int(choice) + 1
        node = bot_config.graph.get_node_by_class_number(5)

        tbl_messages.add(bot_config.session,
                id_chat = call.message.chat.id,
                tg_id_message = call.message.message_id, 
                message_text = f'вы выбрали {choosen_count} счетчик',
                last_button_id = node.id,
                time = utils.message_datatime(call.message))

        # TODO: сохранение выбранного счетчика 
        utils.send_message(id_chat, f'вы выбрали {choosen_count} счетчик', [])

        node = bot_config.graph.get_node_by_name(node.class_name)

        tbl_messages.add(bot_config.session,
                        id_chat=call.message.chat.id,
                        tg_id_message=call.message.message_id,
                        message_text=node.text,
                        last_button_id=node.id,
                        time=utils.message_datatime(call.message))

        utils.send_message(id_chat, node.text, [])

    # TODO: если нет ни одного счетчика, говорить, что нет счетчиков, выводить на старт