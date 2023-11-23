from ..config import bot_config
from ..utils import utils
from db.crud import *
import datetime
from bot.libs import logger


def is_response_correct(response, id_user, id_chat):
    if response is None or \
       not 'ret_status' in response.keys() or \
       response['ret_status'] != 200 or \
       not 'output' in response.keys() or \
       response['output'] == {}:

        logger.error('Ошибка при обработке ответа от РосКвартала. Не корректный формат ответа.')
        logger.debug(f'{response=}')
        send_error_message(id_user, id_chat)
        return False
    return True


def send_error_message(id_user, id_chat):
    logger.info('Пользователю выведенно сообщение о возникновении ошибки при отправке запроса в РосКвартал')

    message_text = 'При получении информации от управляющей компаниии возникла ошибка.\n' + \
                    'Информация об ошибке отправлена в РосКвартал.\n\n' + \
                    'Для отправки заявки обратитесь в управляющую компанию по номеру: +7900...'

    tbl_requests.close_requests(bot_config.session, id_chat, 'ERROR')
    bot_config.bot.send_message(id_user, message_text)


def start_after_RK(id_chat, id_user):
    tbl_messages.add(bot_config.session,
                            id_chat = id_chat,
                            tg_id_message = 1, 
                            message_text = '/start', 
                            last_button_id = bot_config.start_node_id,
                            time = datetime.datetime.now())
            
    start_node = bot_config.graph.get_node_by_id(bot_config.start_node_id)
    buttons = utils.make_buttons(start_node)        
    utils.send_message(id_user, start_node.text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)

