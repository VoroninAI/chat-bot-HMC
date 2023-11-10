from db.crud import *
from libs import bot_config, utils
from telebot import types


def counters_verification_form(id_user, id_home, message, node):
    counters_list = tbl_counterdata.get_counters_by_home_id(bot_config.session, id_home)

    counters = {}
    for index, count_dict in enumerate(counters_list):
        counters[index] = 'Расположение: ' + str(count_dict['place']) + \
                          ', тип : ' +       str(count_dict['type'])
    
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
    
    node = bot_config.graph.get_node_by_class_number(5)
    id_chat = call.message.chat.id
    cur_req = tbl_requests.get_request_by_id_chat_not_json(bot_config.session,id_chat)
    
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
        cur_req = tbl_requests.get_request_by_id_chat_not_json(bot_config.session, id_chat)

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
