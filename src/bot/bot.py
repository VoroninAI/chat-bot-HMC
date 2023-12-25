import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import logging
logging.getLogger('pika').setLevel(logging.CRITICAL)
logging.getLogger('telebot').setLevel(logging.CRITICAL)
logging.getLogger('urllib3').setLevel(logging.CRITICAL)
import requests
requests.packages.urllib3.disable_warnings() 
from datetime import datetime

from db.crud import (
    tbl_requests, tbl_chats,
    tbl_messages, tbl_users,
    tbl_homedata, tbl_counterdata,
    tbl_mdvalues
)
from libs.config import bot_config, Buttons, Messages
from libs.quick_commands import (
    #command_start,
    command_about_company,
    command_help, 
    is_timeout_expired,
    get_phone_number
)
from libs.neural_handler import neural_handler
from libs.utils import utils
from libs.verification_forms.check_request import (
    send_request_verification_answer, 
    check_request_verification_answer, 
    check_request_verification_form
)
from libs.verification_forms._class import start_after_verification
from libs.verification_forms.counters import counters_verification_form
from libs.verification_forms.choose_address import (
    choose_address_verification_form,
    choose_address_verification_answer,
    add_adress
)
from libs.verification_forms.delete_address import delete_address_verification_answer, delete_address_verification_form
from libs.verification_forms.edit_request import edit_request_field_verification_answer
from libs import logger
from telebot import types
from libs.RK_requests.get_user_info import get_user_info


class Bot:
    def __init__(self):
        logger.info('Started bot')
        @bot_config.bot.message_handler(commands=['start'])
        def command_start_handle(message: dict) -> None:
            try:
                self.command_start(message)
            except Exception as e:
                bot_config.bot.send_message(message.from_user.id, Messages.bot_error.value)
                logger.error(str(e))
        
        @bot_config.bot.message_handler(commands=['about_company'])
        def command_about_company_handle(message: dict) -> None:
            try:
                command_about_company(message)
            except Exception as e:
                bot_config.bot.send_message(message.from_user.id, Messages.bot_error.value)
                logger.error(str(e))

        @bot_config.bot.message_handler(commands=['help'])
        def command_help_handle(message: dict) -> None:
            try:
                command_help(message)
            except Exception as e:
                bot_config.bot.send_message(message.from_user.id, Messages.bot_error.value)
                logger.error(str(e))

        @bot_config.bot.message_handler(commands=['cancel'])
        def cancel_handle(message: dict) -> None:
            try:
                self.cancel_verification_form(message)
            except Exception as e:
                bot_config.bot.send_message(message.from_user.id, Messages.bot_error.value)
                logger.error(str(e))

        @bot_config.bot.message_handler(content_types=['contact'])
        def contact_handle(message):
            try:
                self.contact_handler(message)
            except Exception as e:
                bot_config.bot.send_message(message.from_user.id, Messages.bot_error.value)
                logger.error(str(e))

        @bot_config.bot.message_handler(content_types=['text'])
        def text_message_handeler(message: dict) -> None:
            try:
                self.message_handeler(message)
            except Exception as e:
                bot_config.bot.send_message(message.from_user.id, Messages.bot_error.value)
                logger.error(str(e))

        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('do_choice_') \
                                               or call.data == 'other_addr' or call.data == 'del_addr')
        def choose_address_verification_answer_handler(call)-> None:
            try:
                choose_address_verification_answer(call)
            except Exception as e:
                bot_config.bot.send_message(call.message.chat.id, Messages.bot_error.value)
                logger.error(str(e))

        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('do_del_'))
        def delete_address_verification_answer_handler(call)-> None:
            try:
                delete_address_verification_answer(call)
            except Exception as e:
                bot_config.bot.send_message(call.message.chat.id, Messages.bot_error.value)
                logger.error(str(e))

        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['cancel_yes','cancel_no'])
        def cancel_verification_answer_handler(call) -> None:
            try:
                self.cancel_verification_answer(call)
            except Exception as e:
                bot_config.bot.send_message(call.message.chat.id, Messages.bot_error.value)
                logger.error(str(e))
        
        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['class_yes','class_no'])
        def class_verification_answer_handler(call) -> None:
            try:
                self.class_verification_answer(call)
            except Exception as e:
                bot_config.bot.send_message(call.message.chat.id, Messages.bot_error.value)
                logger.error(str(e))

        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('counters_'))
        def counter_verification_answer_handler(call)-> None:
            try:
                self.counters_verification_answer(call)
            except Exception as e:
                bot_config.bot.send_message(call.message.chat.id, Messages.bot_error.value)
                logger.error(str(e))

        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['correct_yes','correct_no'])
        def check_request_verification_answer_handler(call) -> None:
            try:
                check_request_verification_answer(call)
            except Exception as e:
                bot_config.bot.send_message(call.message.chat.id, Messages.bot_error.value)
                logger.error(str(e))

        @bot_config.bot.callback_query_handler(func=lambda call: call.data in ['confirm_yes','confirm_no'])
        def request_confirm__verification_answer_handler(call) -> None:
            try:
                send_request_verification_answer(call)
            except Exception as e:
                bot_config.bot.send_message(call.message.chat.id, Messages.bot_error.value)
                logger.error(str(e))

        @bot_config.bot.callback_query_handler(func=lambda call: call.data.startswith('edit_field_'))
        def edit_request_field_verification_answer_handler(call)-> None:
            try:
                edit_request_field_verification_answer(call)
            except Exception as e:
                bot_config.bot.send_message(call.message.chat.id, Messages.bot_error.value)
                logger.error(str(e))

        while True:
            try:
                bot_config.bot.polling(none_stop=True, interval=0)
            except Exception as e:
                logger.critical('Критическая ошибка, рестартую бота')
                logger.critical(str(e))


    def message_handeler(self, message: dict) -> None:
        """Основная функция обработки сообщений.

        Args:
            message (dict): объект сообщения
        """
        
        try:
            logger.info(f'Обработка сообщения от пользователя {message.from_user.id} в message_handeler')
            logger.info(f'Сообщение: \"{message.text}\"')

            if is_timeout_expired(message):
                return

            phone_number =  self.check_phone_in_bd(message)

            if phone_number is None:
                get_phone_number(message)
                return
            
            # phone_number = self.check_phone_in_bd(message)
            user_data = tbl_users.get_user_data(bot_config.session, message.from_user.id)
            if (not user_data is None and 
            (not 'phone_number' in user_data.keys() or user_data['phone_number'] is None)):
                # self.contact_handler(message)
                phone_number = tbl_users.get_phone_number(bot_config.session, message.from_user.id)
            
            id_chat = message.chat.id
            id_user = message.from_user.id
            message.text = utils.clear_text(message.text)
            cur_cnt_buttons_on_kb = bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD
            message_time = utils.message_datatime(message)

            # находим состояние, в котором находился диалог ранее
            node, cur_cnt_buttons_on_kb, last_button_id = utils.get_cur_node_by_text(message.text, id_chat)

            if last_button_id is None:
                last_button_id = bot_config.start_node_id

            parent_node = bot_config.graph.get_node_by_id(last_button_id)

            # Валидация текста
            if parent_node.input_type is not None:
                output = utils.validate_input(
                    parent_node.input_type,
                    message.text)

            if not output['flag']:
                bot_config.bot.send_message(id_user, output['msg'], parse_mode="HTML")

                utils.transition_into_node(
                    parent_node.class_name,
                    message.from_user.id)
                return

            request_fields = tbl_requests.get_fields(bot_config.session, id_chat)
            if 'count' in parent_node.input_type:
                db_name = 'prev_' + parent_node.db_field_name
                if db_name in request_fields.keys() and \
                    request_fields[db_name] is not None and \
                    request_fields[db_name] > float(message.text):
                
                    text = Messages.prev_count_prefix.value + str(request_fields[db_name]) + \
                           Messages.prev_count_postfix.value
                    bot_config.bot.send_message(id_user, text)
                    return

            # Ввод текстового ответа
            # если сообщение - ответ на вопрос из сценария
            if node is None and parent_node is not None:
                child_node = bot_config.graph.get_child_node(parent_node.id)

                if parent_node.db_field_name is not None:
                    tmp_node = parent_node

                    if parent_node.db_field_name in request_fields and \
                       request_fields[parent_node.db_field_name] is not None:
                        tmp_node = bot_config.graph.get_child_node(parent_node.id)
                    
                    if tmp_node.db_field_name == 'subclass':
                        tbl_requests.set_subclass(bot_config.session, id_chat, tmp_node.rk_name)
                    else:
                        tbl_requests.set_fields(bot_config.session, id_user, id_chat, 
                                            tmp_node.db_field_name, message.text)

                if parent_node.input_type == 'BUTTOMS AND TEXT':
                    self.text_handler(message, last_button_id, cur_cnt_buttons_on_kb)
                    bot_config.verification_started = False
                    return

                elif parent_node.input_type == "BUTTOMS":
                    message_text = Messages.buttons_error.value
                    tbl_messages.add(bot_config.session, id_chat, message.message_id, 
                                    message_text, last_button_id, message_time)
                    
                    utils.send_message(id_user, message_text, [])
                    self.button_handler(parent_node, cur_cnt_buttons_on_kb, id_user, message.text, message.id, message_time, id_chat, message)
                    return

                else:
                    if parent_node.input_type == 'TEXT':
                        tbl_requests.text_append(bot_config.session, id_chat, message.text)
                    self.button_handler(child_node, cur_cnt_buttons_on_kb, id_user, message.text, message.id, message_time, id_chat, message)
                    return

            if node.db_field_name == 'subclass':
                tbl_requests.set_subclass(bot_config.session, id_chat, node.rk_name)
            
            elif not node.db_field_name is None:
                    tbl_requests.set_fields(bot_config.session, id_user, id_chat, 
                                        node.db_field_name, message.text)

            if node.class_name == 'город':
                choose_address_verification_form(id_user, message, node)
                return

            self.button_handler(node, cur_cnt_buttons_on_kb, id_user, message.text, message.id, message_time, id_chat, message)
        except Exception as e:
            bot_config.bot.send_message(message.from_user.id, Messages.bot_error.value)
            # TODO: завершение заявки
            # raise e


    def text_handler(self, message, last_button_id, cur_cnt_buttons_on_kb) -> None:
        """Обработка текстовых сообщений.
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            last_button_id (int): id последней нажатой кнопки

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        logger.debug(f'Обработка текстового сообщения от пользователя {message.from_user.id} в text_handler')
        id_chat = message.chat.id
        id_user = message.from_user.id
        message_text = message.text

        tbl_messages.add(bot_config.session, id_chat, message.message_id, 
                         message.text, last_button_id, utils.message_datatime(message))
        
        is_cls_needed = tbl_requests.get_class(bot_config.session, message.chat.id) is None

        if is_cls_needed:
            neural_handler(message)

        # если было подтверждение класса, переходим в нужное состояние
        if bot_config.verification_started:
            return

        # находим последнее состояние и переходим в следующее
        child_node = bot_config.graph.get_child_node(last_button_id)
        
        # пришли в терминальную вершину, переход к следующему сценарию
        if child_node is None:
            self.next_sheme(message, last_button_id)
            return

        # находимся в середине сценария, продолжаем сценарий по кнопкам
        message_time = utils.message_datatime(message)
        self.button_handler(child_node, cur_cnt_buttons_on_kb, id_user, message_text, 
                            message.id, message_time, id_chat, message)


    def button_handler(self, node, cur_cnt_buttons_on_kb, 
                       id_user, message_text, message_id, 
                       message_time, id_chat, message = None) -> None:
        """Обработка кнопок. 
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            node (Node): вешина (состояние диалога), в котором находимся

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        logger.debug(f'Обработка нажатия на кнопку пользователем {id_user} в button_handler')

        if node is None:
            self.next_sheme(message)
            return

        tbl_messages.add(bot_config.session, id_chat, message_id, 
                         message_text, node.id, message_time)

        # если уже вводили описание заявки, то не запрашиваем его снова
        request_fields = tbl_requests.get_fields(bot_config.session, id_chat)

        if node.db_field_name == 'subclass' and 'text' in request_fields.keys():
            # TODO: сделать переход на следующую ноду
            # node = bot_config.graph.get_child_node(node.id)
            # button_handler(node)
            self.next_sheme(message, node.id)
            return

        # вершина, которая не содержит кнопок, вместо этого список вопросов
        if node.node_type == 'SKIP':
            # пропускаем эту вершину, переходим к списку вопросов
            node = bot_config.graph.get_child_node(node.id)

            tbl_messages.add(bot_config.session, id_chat, message_id, 
                             message_text, node.id, message_time)
            # TODO: добавить проверку что в реквестах есть все 
            # необходимые поля с адресом (адрес уже есть)

        if node.input_type == Buttons.counters_type.value and \
            ('id_homedata' not in request_fields or request_fields['id_homedata'] is None):
            tbl_requests.set_class(bot_config.session, id_chat, node.class_number)
            choose_address_verification_form(id_user, message, node)
            return
 
        # если пользователь вводит текст там, где нужно нажать кнопку
        # status = tbl_chats.get_status(bot_config.session, message.chat.id)

        # if status == 'EDIT_FORM': # and node.class_name != Buttons.counters_text.value
        #     choose_address_verification_form(id_user, message, node)
        #     return
            
        if not node.class_number is None:
            tbl_requests.set_class(bot_config.session, id_chat, node.class_number)
        
        # пропускаем вопросы, ответы на которые уже в БД
        is_node_changed = self.skip_non_empty_fields(node, message)

        if is_node_changed:
            return

        if node.class_name == 'город':
            choose_address_verification_form(id_user, message, node)
            return

        # выводим следующий уровень классификации
        buttons = utils.make_buttons(node)

        if cur_cnt_buttons_on_kb != bot_config.INF:
            message_text = node.text
        else:
            # вывод полного списка кнопок
            message_text = Buttons.output_full_list.value

        utils.send_message(id_user, message_text, buttons, cur_cnt_buttons_on_kb)


    def check_fields(self, class_, id_chat) -> None:
        print('check_fields')
        ner_dict = tbl_requests.get_fields(self.session, id_chat)
        class_fields =  self.req_fields[str(class_)]
        all_filds_exists = True
        missing_fields = []

        if ner_dict is None:
            return class_fields
        
        if class_ == 5:
            for i in  class_fields[:-3]:
                if len(ner_dict[i]) < 1 or ner_dict[i] == None:
                    all_filds_exists = False
                    missing_fields.append(i)
            if ner_dict['electricity'] == None  and ner_dict['cold_water'] == None and ner_dict['hot_water'] == None:
                all_filds_exists = False
                missing_fields.append('hot_water')
                missing_fields.append('cold_water')
                missing_fields.append('electricity')
            return all_filds_exists, missing_fields
        
        for i in class_fields:
            if len(ner_dict[i]) < 1 or ner_dict[i] == None:
                all_filds_exists = False
                missing_fields.append(i)

        return all_filds_exists, missing_fields


    def fill_empty_fields(self, _class, message):
        print('fill_empty_fields')
        empty_fields = self.get_empty_fields(_class, message.chat.id)
        
        if empty_fields is None or len(empty_fields) == 0:
            # TODO: отправка заявки
            ...

        if _class == 5:
            request_fields = tbl_requests.get_fields(bot_config.session, message.chat.id)
            
            if request_fields is None or \
               'counter_type' not in request_fields or \
               request_fields['counter_type'] is None or \
               request_fields['counter_type'] == '':
                node_name = Buttons.counters_text.value
            
            else:
                if request_fields['counter_type'] == 'Электричство':
                    # TODO: отправка заявки
                    ...
                
                if request_fields['counter_type'] == 'Холодная вода':
                    prefix = 'cold'
                elif request_fields['counter_type'] == 'Горячая вода':
                    prefix = 'hot'

                if request_fields['counter_place'] is None:
                    node_name = prefix + '_counter_place'
                elif request_fields['count'] is None:
                    node_name = prefix + '_count'
                else:
                    # TODO: отправка заявки
                    ...
              
                request_fields['counter_type'] 
                node_name = request_fields['counter_type'] 

        # переходим в состояние для заполнения первого поля 
        node_name = self.node_by_field[empty_fields[0]]
        cur_node, cur_cnt_buttons_on_kb, last_button_id = utils.get_cur_node_by_text(node_name, message.chat.id)
        message_time = utils.message_datatime(message)

        self.button_handler(self, cur_node, cur_cnt_buttons_on_kb, message.from_user.id, 
                            message.text, message.id, message_time, message.chat.id)


    def choose_address_verification_answer(self, call):
        if not hasattr(call, 'data'):
            self.message_handeler(call)

        id_chat = call.message.chat.id
        id_user = call.from_user.id
        message_time = utils.message_datatime(call.message)
        
        address = tbl_homedata.get_addresses(
                                    bot_config.session, id_chat)
        
        node = bot_config.graph.get_node_by_class_number(5)
        if call.data.startswith('do_choice_'):
            addres_number = call.data.split('_')[2]

            if not addres_number:
                # TODO: как может возникнуть такой вариант?  
                # ХD
                return
            
            message_text = f'вы выбрали адрес {int(addres_number) + 1}'
            
            tbl_messages.add(bot_config.session,
                                id_chat = call.message.chat.id,
                                tg_id_message = call.message.message_id, 
                                message_text = message_text,
                                last_button_id = node.id,
                                time = message_time)
            
            utils.send_message(id_chat, message_text, [])
            choosen_address = address[int(addres_number)]

            for field in choosen_address:
                tbl_requests.set_fields(bot_config.session, 
                                        id_chat, 
                                        id_user,
                                        field, 
                                        choosen_address[field])

            counters_verification_form(id_user, choosen_address['home_id'])

        elif call.data =='del_addr':
            delete_address_verification_form(call)

        elif call.data == 'other_addr':
            add_adress(call.from_user.id, call.message.chat.id, call.message.message_id, message_time)


    def class_verification_answer(self, call):
        print('class_verification_answer')
        if not hasattr(call, 'data'):
            if call.text == '/start':
                self.command_start(call)
            else:
                self.message_handeler(call)
            return

        id_chat = call.from_user.id
        call.message.from_user.id = id_chat
        call.message.chat.id = id_chat
        bot_config.bot.edit_message_reply_markup(chat_id=id_chat, message_id=call.message.id, reply_markup=None)

        if call.data == 'class_yes':
            # получаем из БД класс для подтверждения
            node_id = tbl_messages.get_last_button_id(bot_config.session, id_chat)
            node = bot_config.graph.get_node_by_id(node_id)
            tbl_requests.set_class(bot_config.session, id_chat, node.class_number)
            
            if node.db_field_name == 'subclass':
                tbl_requests.set_subclass(bot_config.session, id_chat, node.subclass_name)

            # переходим в нужное состояние
            # TODO: поменять на transition_into_node
            id_user = tbl_chats.get_user_by_chat_id(bot_config.session, id_chat)
            message_time = utils.message_datatime(call.message)

            self.button_handler(node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD,
                                id_user, node.text, call.message.id, message_time, id_chat, call.message)

        if call.data == 'class_no':
            text = 'Не удалось распознать класс. Опишите проблему более подробно или выберите класс при помощи кнопок'
            # start_after_verification(call, text)
            utils.transition_into_node('start', id_chat, text)


    def cancel_verification_form(self, message) -> None:
        """Вывод формы для подтверждения завершения диалога

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        print('cancel_verification_form')
        id_user = message.from_user.id

        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("Да", callback_data='cancel_yes'),
            types.InlineKeyboardButton("Нет", callback_data='cancel_no'))
        
        # tbl_chats.set_status(bot_config.session, 
        #                         message.chat.id, 
        #                         'EDIT_FORM')
        bot_config.bot.send_message(message.from_user.id, f'Вы действительно хотите завершить диалог?', reply_markup=markup)

        return bot_config.bot.register_next_step_handler(message, self.cancel_verification_answer)


    def cancel_verification_answer(self, call):
        """Обработка ответа на форму подтверждения завершения диалога

        Args:
            call (dict): объект сообщения, полученный из телеграмма
        """
        print('cancel_verification_answer')
        if not hasattr(call, 'data'):
            if call.text == '/start':
                self.command_start(call)
            else:
                self.message_handeler(call)
            return
        bot_config.bot.edit_message_reply_markup(chat_id=call.from_user.id, message_id=call.message.id, reply_markup=None)
        # tbl_chats.set_status(bot_config.session, 
        #                 call.message.chat.id, 
        #                 'SMART_REQUEST')
        
        if call.data == 'cancel_yes':
            tbl_requests.close_requests(bot_config.session, call.message.chat.id, 'TIMEOUT')
            text = 'Диалог завершен.\n\nДля начала нового диалога введите команду /start.'
            bot_config.bot.send_message(call.message.chat.id, text)
            return

        if call.data == 'cancel_no':
            last_button_id = tbl_messages.get_last_button_id(bot_config.session, call.message.chat.id)
            cur_node = bot_config.graph.get_node_by_id(last_button_id)
            buttons = utils.make_buttons(cur_node)
            text = 'Продолжается заполнение заявки. ' + cur_node.text
            utils.send_message(call.from_user.id, text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)
            return


    def skip_non_empty_fields(self, node, message):
        logger.debug(f'skip_non_empty_fields {node.class_name=}')
        id_chat = message.chat.id
        if node is None:
            return node, False

        is_node_changed = False

        if node.db_field_name in bot_config.fields_system_names.keys() or \
           node.node_type == 'SKIP':  

            while not node is None and \
                 ((node.db_field_name in bot_config.fields_system_names.keys() and \
                 utils.is_field_in_db(id_chat, node.db_field_name)) or \
                 node.node_type == 'SKIP'):

                node = bot_config.graph.get_child_node(node.id)
                is_node_changed = True

        if is_node_changed:
            # прошли все сценарии
            if node is None:
                self.next_sheme(message)
                return is_node_changed
            
            message_time = utils.message_datatime(message)
            self.button_handler(node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, id_chat,
                                node.text, message.id, message_time, id_chat, message)
            return is_node_changed

        return is_node_changed


    def next_sheme(self, message, node_id = None):
        """Переход к следующему сценарию. 
        Если все сценарии пройдены, переходим к отправке заявки.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        logger.debug('Переход к следующему сценарию в next_sheme')

        cnt_buttoms_on_kb = bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD
        id_user = message.from_user.id
        id_chat = message.chat.id

        cur_sheme_in_graph = tbl_chats.get_stage(bot_config.session, id_chat)
        cur_sheme_in_graph += 1
        new_start_node = bot_config.graph.next_sheme(cur_sheme_in_graph)
        tbl_chats.set_stage(bot_config.session, id_chat, cur_sheme_in_graph)

        # прошли все сценарии, 
        # отправляем заявку в росквартал
        if new_start_node is None:
            check_request_verification_form(id_user, id_chat, message)
            # TODO: chat.stage = 0 in db
            return

        # пропускаем вопросы, ответы на которые уже в БД
        is_node_changed = self.skip_non_empty_fields(new_start_node, message)

        if is_node_changed:
            return
            # # прошли все сценарии
            # if new_start_node is None:
            #     check_request_verification_form(id_user, id_chat, message)
            #     return

        if new_start_node.class_name == 'город':
            choose_address_verification_form(id_user, message, new_start_node)
            return

        tbl_messages.add(bot_config.session,
                         id_chat = id_chat,
                         tg_id_message = message.message_id,
                         message_text = new_start_node.text,
                         last_button_id = new_start_node.id,
                         time = utils.message_datatime(message))

        # если находимся в вершине которую нужно пропустить 
        # (вершина со списком вопросов вместо кнопок),
        # переходим в следующую вершину
        if new_start_node.node_type == 'SKIP':
            new_start_node = bot_config.graph.get_child_node(new_start_node.id)
            tbl_messages.add(bot_config.session, 
                             id_chat = id_chat, 
                             tg_id_message = message.message_id, 
                             message_text = new_start_node.text,
                             last_button_id = new_start_node.id,
                             time = utils.message_datatime(message)) 
        buttons = utils.make_buttons(new_start_node)
        message_text = new_start_node.text

        utils.send_message(id_user, message_text, buttons, cnt_buttoms_on_kb)


    def command_start(self, message: dict) -> None:
        """Обработка команды "/start". Выводится приветственное 
        сообщение и кнопки с первым уровнем классификации.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        logger.info(f'Введена команда /start пользователем {message.from_user.id}')

        id_chat = message.chat.id
        id_user = message.from_user.id
        message_dt = utils.message_datatime(message)
        
        utils.add_new_user(id_user, id_chat, 0)
        phone_number =  self.check_phone_in_bd(message)

        if phone_number is None:
            get_phone_number(message)
            return

        logger.info(f'Заполнение информациио пользователе из БД в tbl_requests')
        tbl_requests.close_requests(bot_config.session, id_chat)
        user_data = tbl_users.get_user_data(bot_config.session, id_user)

        if (not user_data is None and 
        (not 'phone_number' in user_data.keys() or user_data['phone_number'] is None)):

            user_data['phone_number'] = phone_number

        tbl_requests.update_fields(bot_config.session, id_user, user_data)

        start_node = bot_config.graph.get_node_by_id(0)

        if start_node.node_type == 'SKIP':
            # пропускаем эту вершину, переходим к списку вопросов
            start_node = bot_config.graph.get_child_node(start_node.id)
            
            tbl_messages.add(bot_config.session, 
                                id_chat = id_chat, 
                                tg_id_message = message.id, 
                                message_text = start_node.text, 
                                last_button_id = start_node.id,
                                time = message_dt)

        # пропускаем вопросы, ответы на которые уже в БД
        is_node_changed = self.skip_non_empty_fields(start_node, message)

        if is_node_changed:
            return

        buttons = utils.make_buttons(start_node)

        tbl_messages.add(bot_config.session,
                    id_chat = id_chat,
                    tg_id_message = message.message_id,
                    message_text = start_node.text,
                    last_button_id = bot_config.start_node_id,
                    time = message_dt)

        utils.send_message(id_user, start_node.text, buttons,
                            bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


    def contact_handler(self, message):
        bot_config.bot.send_message(message.from_user.id, Messages.waiting_phone_check.value)

        tbl_requests.set_fields(bot_config.session, message.chat.id, 
                                message.from_user.id, 'phone_number', message.contact.phone_number)
        
        tbl_users.update_field(
            bot_config.session, 
            message.from_user.id, 
            'phone_number', 
            message.contact.phone_number
        )

        is_user_info_received = get_user_info(
            message.from_user.id, 
            message.chat.id, 
            message.contact.phone_number
        )

        if not is_user_info_received:
            tbl_requests.update_fields(
                        bot_config.session, message.chat.id, {'phone_number': message.contact.phone_number})

        message.text = '/start'
        self.command_start(message)


    def check_phone_in_bd(self, message):
        phone_number = tbl_users.get_phone_number(bot_config.session, message.from_user.id)

        if phone_number is None:
            request_fields = tbl_requests.get_fields(bot_config.session, message.chat.id)

            if not request_fields is None and 'phone_number' in request_fields.keys():
                phone_number = request_fields['phone_number']

        return phone_number


    def counters_verification_answer(self, call):
        print('counters_verification_answer')
        id_chat = call.message.chat.id
        request_fields = tbl_requests.get_fields(bot_config.session,id_chat)
        bot_config.bot.edit_message_reply_markup(chat_id=id_chat, message_id=call.message.id, reply_markup=None)

        choice = call.data.split('_')[1]
        choosen_count = int(choice) + 1
        message_text = f'Выбран счетчик: {choosen_count}'
        bot_config.bot.send_message(id_chat, message_text)

        counters = tbl_counterdata.get_counters_by_home_id(bot_config.session, request_fields['id_homedata'])
        counter = counters[int(choice)]
        mdvalues = tbl_mdvalues.get_values(bot_config.session, counter['id_counterdata'])

        if not 'counter_1' in request_fields.keys() or \
            request_fields['counter_1'] is None or \
            request_fields['counter_1'] == '':

            counter['counter_1'] = None


        counter['counter_2'] = 0.0 if len(mdvalues) < 2 else None
        counter['counter_3'] = 0.0 if len(mdvalues) < 3 else None

        tariff_type = 1

        for i, val in enumerate(mdvalues):
            counter['prev_counter_' + str(val['tariff_type'])] = val['previos_value']
            tariff_type = max(tariff_type, val['tariff_type'])

        counter['tariff_type'] = tariff_type

        #Проверка с предыдущими показаниями для разных тарифов
        # Сравнение для одно тарифных счетчиков
        if counter['tariff_type'] == 1:

            if 'previos_value' in mdvalues[0] and mdvalues[0]['previos_value'] is not None and \
            'counter_1' in request_fields and request_fields['counter_1'] is not None and \
            request_fields['counter_1'] != '':
                if float(request_fields['counter_1']) < float(mdvalues[0]['previos_value']):

                    counter['counter_1'] = None
                else:
                    counter['counter_1'] = request_fields['counter_1']

        # Сравнение для двух тарифных счетчиков
        if counter['tariff_type'] == 2:
            if 'previos_value' in mdvalues[0] and mdvalues[0]['previos_value'] is not None and \
            'counter_1' in request_fields and request_fields['counter_1'] is not None and \
            request_fields['counter_1'] != '':
                if float(request_fields['counter_1']) < float(mdvalues[0]['previos_value']):
                    counter['counter_1'] = None
                else:
                    counter['counter_1'] = request_fields['counter_1']

            if 'previos_value' in mdvalues[1] and mdvalues[1]['previos_value'] is not None and \
            'counter_2' in request_fields and request_fields['counter_2'] is not None and \
            request_fields['counter_2'] != '':
                if float(request_fields['counter_2']) < float(mdvalues[1]['previos_value']):
                    counter['counter_2'] = None
                else:
                    counter['counter_2'] = request_fields['counter_2']


        # Сравнение для трех тарифных счетчиков
        if counter['tariff_type'] == 3:
            if 'previos_value' in mdvalues[0] and mdvalues[0]['previos_value'] is not None and \
            'counter_1' in request_fields and request_fields['counter_1'] is not None and \
            request_fields['counter_1'] != '':
                if float(request_fields['counter_1']) < float(mdvalues[0]['previos_value']):
                    counter['counter_1'] = None
                else:
                    counter['counter_1'] = request_fields['counter_1']

            if 'previos_value' in mdvalues[1] and mdvalues[1]['previos_value'] is not None and \
            'counter_2' in request_fields and request_fields['counter_2'] is not None and \
            request_fields['counter_2'] != '':
                if float(request_fields['counter_2']) < float(mdvalues[1]['previos_value']):
                    counter['counter_2'] = None
                else:
                    counter['counter_2'] = request_fields['counter_2']

            if 'previos_value' in mdvalues[2] and mdvalues[2]['previos_value'] is not None and \
            'counter_3' in request_fields and request_fields['counter_3'] is not None and \
            request_fields['counter_3'] != '':
                if float(request_fields['counter_3']) < float(mdvalues[2]['previos_value']):
                    counter['counter_3'] = None
                else:
                    counter['counter_3'] = request_fields['counter_3']

        tbl_requests.update_fields(bot_config.session, id_chat, counter)

        # print(counter['tariff_type'])
        if counter['tariff_type'] == 1:
            node = bot_config.graph.get_node_by_name('question_counters_1')
            node.text = 'Введите показания:'
            tbl_messages.add(bot_config.session,
                        id_chat = id_chat,
                        tg_id_message = 1, 
                        message_text = node.text, 
                        last_button_id = node.id,
                        time = datetime.now())
            call.message.from_user.id = id_chat

            self.button_handler(node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, id_chat, node.text, 1, datetime.now(), id_chat, call.message)
        else:
            node = bot_config.graph.get_node_by_name('question_counters_1')
            node.text = 'Введите показания по тарифу 1:'
            tbl_messages.add(bot_config.session,
                            id_chat = id_chat,
                            tg_id_message = 1, 
                            message_text = node.text, 
                            last_button_id = node.id,
                            time = datetime.now())
            call.message.from_user.id = id_chat

            self.button_handler(node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, id_chat, node.text, 1, datetime.now(), id_chat, call.message)

        # utils.transition_into_node('question_counters_1', call.message.chat.id)


bot = Bot()