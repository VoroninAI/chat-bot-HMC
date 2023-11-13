from .utils import utils
from db.crud import tbl_users, tbl_homedata, tbl_requests
from .config import bot_config
from rk_handler import rk_handler


def send_request_to_RK_module(id_user , chat_id):
    print('send_request_to_RK_module')

    # обновление данных о пользователе в БД
    request = utils.get_all_request_fields(chat_id)
    user_fields = ['first_name', 'last_name', 'middle_name', 'phone_number']

    for key in user_fields:
        if key in request.keys():
            tbl_users.update_field(bot_config.session, id_user, key, request[key])
    
    home_fields = ['city', 'street', 'building', 'apartment', 'entrance', 'floor']

    for key in home_fields:
        if key in request.keys():
            tbl_homedata.update_field(bot_config.session, id_user, key, request[key])
    
    # TODO: добавить историю сообщений в словарь
    # message_history = utils.get_messages(chat_id)

    text = 'Отправка заявки в RK модуль'
    utils.send_message(id_user, text, [])

    request = rk_handler('addAppeal', request)

    if request is None:
        # TODO: обработка ответа от росквартала
        ...

    #TODO поменять на CONFIRM после обновления миграции
    tbl_requests.close_requests(bot_config.session, chat_id)