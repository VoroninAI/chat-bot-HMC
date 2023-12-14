import uuid
from db.crud import tbl_counterdata, tbl_requests, tbl_users, tbl_homedata
from libs.config import bot_config, Messages
from libs.utils import utils
from typing import Any
from telebot import types
from libs import logger
from libs.RK_requests.check_address import check_address

_err_msg = 'К сожалению, по этому адресу отсутствуют счетчики.\n\n' + \
            'Добавить счетчики может только управляющая компания.\n\n' + \
            'Для передачи показаний обратитесь в управляющую компанию по номеру: +7900...\n\n' + \
            'Для начала нового диалога введите команду /start.'

def get_right_address(db: list[dict[str, Any]], real: list[dict[str, Any]]):
    # TODO:
    comparer = lambda x, y: [ax[key] == ay[key] for ax in x for ay in y for key in set(ax.keys()).intersection(set(ay.keys()))]
    comparements = comparer(db, real)
    # try:
        # i = db.
    
def get_houses_premises_meters(data: list) -> list:
    output = []
    for item in data:
        if 'houseId' in item.keys()\
            and 'premiseId' in item.keys()\
            and 'meters' in item.keys()\
            and len(item['meters']) != 0:
            output.append([
                item['houseId'],
                item['premiseId'],
                item['meters']]
            )

    return output

def counters_verification_form(id_user, id_home):
    logger.debug(f'Выбор счетчиков пользователем {id_user} по адресу {id_home=}')
    # counters = tbl_counterdata.get_counters(bot_config.session, id_home)

    phone_number = tbl_users.get_user_data(bot_config.session, id_user)['phone_number']

    # формирование и отправка запроса в Росквартал на получение данных по счетчикам
    data = {
        'ticket_id': str(uuid.uuid4()),
        'request_type': 'getDeclarant',
        'request_data': {
            'PhoneNumber': phone_number,
        }
    }

    # Получаем новые данные от Росквартала
    output = bot_config.RK(data)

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
    
    # Получаем [idPremise, idHouse, meters] из данных Росквартала
    houses_premises_meters = get_houses_premises_meters(output['output']['addresses'])
    
    request = tbl_requests.get_fields(bot_config.session, id_user)

    if 'id_premise' in request.keys():
        real_premise = request['id_premise']

    if 'id_house' in request.keys():
        real_house = request['id_house']
    
    if 'id_homedata' in request.keys():
        id_home = request['id_homedata']

    if real_house is None or real_premise is None:
        # Получаем текущие данные по пользователю
        real_house, real_premise, _ = tbl_homedata.get_house_premise_ids(bot_config.session, id_user, {'id_homedata': id_home}) 
    
    # Сравниваем, понимаем какие показания счетчиков нужны действительно
    new_meters = None
    for house, premise, meters in houses_premises_meters:
        if house == real_house and real_premise == premise:
            new_meters = meters
            break
    
    if new_meters is None:
        logger.error('Не найдены данные о счетчиках')

    # Обновляем данные счетчиков в БД
    tbl_counterdata.add_by_dict(bot_config.session, id_home, data=new_meters)

    counters = tbl_counterdata.get_counters_by_home_id(bot_config.session, id_home)

    if len(counters) < 1:
        bot_config.bot.send_message(id_user, _err_msg)
        return

    message_text = Messages.choose_counters.value
    buttons = []

    for index, counter in enumerate(counters):
        if counter['tariff_type'] is None or counter['tariff_type'] != 1:
            continue

        counter_text = str(index+1) + ') '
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


def counters_verification_answer(call):
    print('counters_verification_answer')
    id_chat = call.message.chat.id
    request_fields = tbl_requests.get_fields(bot_config.session,id_chat)
    bot_config.bot.edit_message_reply_markup(chat_id=id_chat, message_id=call.message.id, reply_markup=None)

    # if not call.data.startswith('counters_'):
    #     # TODO: сообщение об ошибке, возврат к предыдущему вопросу
    #     return None

    choice = call.data.split('_')[1]

    # if not choice:
    #     # TODO: сообщение об ошибке, возврат к предыдущему вопросу
    #     return None

    choosen_count = int(choice) + 1
    message_text = f'Выбран счетчик: {choosen_count}'
    bot_config.bot.send_message(id_chat, message_text)

    counters = tbl_counterdata.get_counters_by_home_id(bot_config.session, request_fields['id_homedata'])
    counter = counters[int(choice)]
    tbl_requests.update_fields(bot_config.session, id_chat, counter)

    utils.transition_into_node('Передача показаний', call.message.chat.id)