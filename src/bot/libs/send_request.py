from .utils import utils
from db.crud import tbl_users, tbl_homedata, tbl_requests
from .config import bot_config


# def send_request_to_RK_module(id_user , chat_id):
#     print('send_request_to_RK_module')

#     # обновление данных о пользователе в БД
#     request = utils.get_all_request_fields(chat_id)
#     user_fields = ['first_name', 'last_name', 'middle_name', 'phone_number']

#     for key in user_fields:
#         if key in request.keys():
#             tbl_users.update_field(bot_config.session, id_user, key, request[key])
    
#     home_fields = ['city', 'street', 'building', 'apartment', 'entrance', 'floor']

#     for key in home_fields:
#         if not key in request.keys():
#             request[key] = None

#     tbl_homedata.add(bot_config.session, None, id_user, request['city'], request['street'],
#                      request['building'], request['apartment'], request['entrance'], request['floor'])
    
#     # TODO: собрать dict со всеми полями заявки
#     request_fields = utils.get_all_request_fields(chat_id)
#     # message_history = utils.get_messages(chat_id)

#     text = 'Заглушка. Отправка заявки в RK модуль'
#     utils.send_message(id_user, text, [])
#     # TODO: отправка заявки в RK модуль

#     #TODO поменять на CONFIRM после обновления миграции
#     tbl_requests.close_requests(bot_config.session, chat_id)