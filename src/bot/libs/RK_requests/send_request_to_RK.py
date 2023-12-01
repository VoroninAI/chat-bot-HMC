from ..config import bot_config
from ..utils import utils
from db.crud import *
from .procces_response import *
from bot.libs import logger


def send_request_to_RK_module(id_user , id_chat):
    # TODO: обработать return
    try:
        logger.info(f'Отправка заявки в РосКвартал от пользователя {id_user}')
        # обновление данных о пользователе в БД
        request = utils.get_all_request_fields(id_chat)
        user_fields = ['first_name', 'last_name', 'middle_name', 'phone_number']

        for key in user_fields:
            if key in request.keys() and not request[key] is None:
                tbl_users.update_field(bot_config.session, id_user, key, request[key])

        for key in bot_config.address_fields:
            if key in request.keys() and not request[key] is None:
                tbl_homedata.update_field(bot_config.session, id_user, key, request[key])
        
        # TODO: добавить историю сообщений в словарь
        # message_history = utils.get_messages(id_chat)

        node = bot_config.graph.get_node_by_name(request['_class'])
        class_name_for_appeal = node.rk_name
        subclass_name_for_appeal = request['subclass']

        # Удаление пробелов в начале и конце строки
        subclass_name_for_appeal = subclass_name_for_appeal.strip()
        node = bot_config.graph.get_node_by_name(request['_class'])
        
        
        if request['_class'] == 5:
            request_type = 'addMeteringDevicesRecord'
            bot_config.bot.send_message('Заглушка. Отправка показаний', id_user)
            return

        rk_request = {
            'ticket_id': 'def',
            'request_type': 'addAppeal',
            'request_data': {
                'tag': None,
                "HouseId": int(request['id_house']),
                "PremiseId" : int(request['id_premise']),
                "IsResidential" : request['is_residential'],
                "DeclarantId" : int(request['declarant_id']),
                "PhoneNumber" : request['phone_number'],
                "Description" : '', # TODO: записать историю сообщений.
                "AiDescription" : '',
                "AppealWorkGroupName" : class_name_for_appeal,
                "AppealWorkName" : subclass_name_for_appeal,
            }
        }
        response = bot_config.rk(rk_request)

        if not is_response_correct(response, id_user, id_chat):
            return

        data = response['output']

        tbl_requests.set_fields(bot_config.session, id_chat, id_user, 'appealNumber', data['appealNumber'])
        tbl_requests.close_requests(bot_config.session, id_chat, 'ACCEPTED')

        request_number = str(data['appealNumber'])
        message_text = Messages.request_sended.value + '\n' + \
                        Messages.request_number.value + request_number + '.\n\n' + \
                        Messages.new_dialog.value

        bot_config.bot.send_message(id_user, message_text)
        logger.info(f'Заявка {request_number}, отправлена в РосКвартал от пользователя {id_user}')

    except Exception as e:
        logger.error(f'Ошибка при отправке запроса в RK модуль')
        logger.error(str(e))
        send_error_message(id_chat, id_user)
        return