from .utils import utils
from ..db.crud import tbl_users
from .config import bot_config


def send_request_to_RK_module(id_user , chat_id):
    print('send_request_to_RK_module')

    request = utils.get_all_request_fields(chat_id)
    user_fields = ['first_name', 'last_name', 'surname', 'phone_namber']

    for key in user_fields:
        if key in request.keys():
            tbl_users.update_field(bot_config.session, id_user, key, request[key])
    
    
    # TODO: обновление адреса в БД
    # home_fields = ['street', 'building', 'apartment', 'entrance', 'floor']

    # for key in user_fields:
    #     if key in request.keys():
    #         tbl_users.update_field(bot_config.session, id_user, key, request[key])
    
    text = 'Отправка заявки в RK модуль'
    utils.send_message(id_user, text, [])
    # TODO: отправка заявки в RK модуль