from datetime import datetime
import re
from telebot import types
import telebot
from libs.config import Buttons, bot_config
from libs.graph.graph import Node
from libs import logger
from typing import Any
from db.crud import tbl_messages, tbl_chats, tbl_requests, tbl_users
from libs.number_extractor.extractor import number_extractor


class Checker:
    @staticmethod
    def ok_dict(msg = None) -> dict[str, Any]:
        logger.info('Данные прошли проверку')
        return {'flag': True, 'msg': ''}
    
    @staticmethod
    def err_dict(err: str) -> dict[str, Any]:
        logger.info('Данные не прошли проверку')
        return {'flag': False, 'msg': err}

    @staticmethod
    def phone_number(number: str) -> bool:
        if re.search(r'^\+?7?-?(\d-?){10}|8-?(\d-?){10}', number) is None:
            err = 'Номер телефона может состоять только из цифр и "+". Попробуйте еще раз.'
            return Checker.err_dict(err)
        return Checker.ok_dict()
    
    @staticmethod
    def address(address: str) -> bool:
        if re.search(r'^[\d,\.\/\\\sА-ЯЁа-яё]+$', address) is None:
            err = 'Введенные данные некорректны. Попробуйте еще раз.'
            return Checker.err_dict(err)
        return Checker.ok_dict()

    @staticmethod
    def base_check(text: str) -> bool:
        if re.search(r'[^А-ЯЁа-яё\-\s]', text):
            err = 'Введенные данные некорректны. Попробуйте еще раз.'
            return Checker.err_dict(err)
        return Checker.ok_dict()
    
    @staticmethod
    def apartment(apart: str) -> bool:
        if re.search(r'\d+\s?\w?', apart) is None:
            err = 'Введенные данные некорректны. Попробуйте еще раз.'
            return Checker.err_dict(err)
        return Checker.ok_dict()
    
    @staticmethod
    def numbers(number: str) -> bool:
        if re.search(r'[^\d]', number):
            err = 'Введенные данные могут быть только цифрами. Попробуйте еще раз.'
            return Checker.err_dict(err)
            
        return Checker.ok_dict()

    @staticmethod
    def check_numbers(input_string: str):
        is_counter = True
        err = 'Введенные данные могут быть только цифрами. Попробуйте еще раз.'
        # Проверяем, что строка не пустая
        if not input_string:
            is_counter = False
        
        # Проверяем, что все символы в строке являются цифрами,
        # точками или запятыми
        allowed_chars = set('0123456789.,')
        if not all(char in allowed_chars for char in input_string):
            is_counter = False
        
        # Проверяем, что в строке не более одной точки или запятой
        decimal_count = input_string.count('.') + input_string.count(',')
        if decimal_count > 1:
            is_counter = False
        
        # Если есть точка или запятая, проверяем количество знаков после нее
        if '.' in input_string or ',' in input_string:
            decimal_index = max(input_string.rfind('.'), input_string.rfind(','))
            digits_after_decimal = len(input_string) - decimal_index - 1
            if digits_after_decimal > 3:
                is_counter = False
        
        if '.' in input_string or ',' in input_string:
            decimal_index = max(input_string.rfind('.'), input_string.rfind(','))
            if decimal_index > 7:
                is_counter = False
        
        if is_counter:
            return Checker.ok_dict()
        else:
            return Checker.err_dict(err)

class Utils:
    def __init__(self) -> None:
        self.type_correspondance = {
            "phone_number": Checker.phone_number,
            "name": Checker.base_check,
            "city": Checker.base_check,
            "street": Checker.address,
            "building": Checker.address,
            "apartment": Checker.apartment,
            "entrance": Checker.numbers,
            "floor": Checker.numbers,
            "count": Checker.check_numbers,
            "counter_1": Checker.check_numbers,
            "counter_2": Checker.check_numbers,
            "counter_3": Checker.check_numbers,
            "BUTTOMS": Checker.ok_dict,
            "BUTTOMS AND TEXT": Checker.ok_dict,
            "TEXT": Checker.ok_dict
            # "ENTRANCE": Checker.numbers,
        }


    def send_message(self, 
                     id_user: int, 
                     message_text: str, 
                     buttons: list[str] = [],
                     cur_cnt_buttons_on_kb = 3) -> None:
        """Формирование итогового списка кнопок и 
        отправка его вместе с текстом сообщения.

        Args:
            id_user (int): идентификатор пользователя, 
            которому отправляем сообщение
            
            message_text (str): текст сообщения

            buttons (list[str]): полный список кнопок для отправки

            cur_cnt_buttons_on_kb (int, optional): количество кнопок 
            для вывода без учета "сопутствующих" кнопок. Defaults to 3.
        """
        logger.info(f'Отправленно сообщение пользователю {id_user}')
        logger.info(f'Сообщение: \"{message_text}\"')

        # выводим кнопку "полный список", если она не была нажата 
        # и количество кнопок больше допустимого
        if cur_cnt_buttons_on_kb != bot_config.INF and \
            cur_cnt_buttons_on_kb < len(buttons) - 1:

            buttons = buttons[:cur_cnt_buttons_on_kb]
            buttons.append(Buttons.full_list_button.value)

        if buttons == []:
            markup = telebot.types.ReplyKeyboardRemove()
        else:
            markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
            markup.add(*buttons)

        bot_config.bot.send_message(id_user, message_text, reply_markup=markup, parse_mode="HTML")


    def message_datatime(self, message: dict) -> datetime:
        """Преобразование даты и времени 
        сообщения к типу datetime

        Args:
            message (dict): объект сообщения

        Returns:
            datetime: дата и время сообщения в типе datetime
        """
        dt = datetime.fromtimestamp(message.date)
        return dt
    

    def make_buttons(self, node: Node) -> list[str]:
        """Получение списка названий кнопок (подклассов)
        для конкретного состояния (вершины графа).

        Args:
            node (Node): вершина графа для которой 

            получаем кнопки (подклассы)

        Returns:
            list[str]: список названий кнопок
        """
        buttons = []
        
        if node.buttons is None:
            return buttons
        
        for button_name in node.buttons:
            buttons.append(button_name)
        return buttons


    def make_markup_buttons(self, buttons: list, callback_prefix: str, callback_names: list = None):
        if callback_names is None:
            callback_names = [str(i) for i in range(len(buttons))]
        
        buttons_in_row = 0
        inline_buttons = []
        keyboard = []

        for i in range(len(buttons)):
            if buttons_in_row % 2 == 0:
                keyboard.append(inline_buttons)
                inline_buttons = []

            inline_buttons.append(types.InlineKeyboardButton(str(buttons[i]), 
                                        callback_data = callback_prefix + callback_names[i]))
            
            buttons_in_row += 1
            
        keyboard.append(inline_buttons)
        return keyboard


    def get_cur_node_by_text(self, text: str, id_chat: int):
        """Поиск состояния (вершины графа) по тексту сообщения

        Args:
            text (str): текст сообщения

            id_user (int): идентификатор пользователя в телеграмме

        Returns:
            tuple(Node, int, int): вершина графа, 
            количество кнопок для вывода, id предыдушей кнопки
        """
        last_button_id = tbl_messages.get_last_button_id(bot_config.session, id_chat)

        if text == 'Назад':
            # получаем id предыдущей кнопки
            parent_node = bot_config.graph.get_node_by_id(last_button_id)
            
            # если до этого была выбрана терминальная вершина, 
            # то надо вернуться на два шага назад
            if parent_node.node_type == 'END':
                parent_node = bot_config.graph.get_node_by_id(parent_node.parent_id)
                return parent_node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
                
            # если дважды нажали кнопку "назад", last_button будет текущей кнопкой, 
            # надо дважды подняться по предкам
            if last_button_id == parent_node.id:
                parent_node = bot_config.graph.get_node_by_id(parent_node.parent_id)
                return parent_node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id

            # получаем объект предыдущей кнопки, 
            # если не находимся в кнопке start
            if parent_node.parent_id != -1:
                return parent_node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
            
            cur_node = bot_config.graph.get_node_by_id(self.start_node_id)
            return cur_node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
        
        if text == 'Полный список':
            # получаем кнопку, которая была выбрана 
            # на предыдущем шаге
            return bot_config.graph.get_node_by_id(last_button_id), bot_config.INF, last_button_id

        # поиск вершины  в графе
        for _, node in bot_config.graph.lst_nodes.items():
            if node.class_name == text:
                # запоминаем, какую кнопку выбрал пользователь
                return node, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
        
        return None, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id


    # def remember_subclass(self, node_id, id_chat):
    #     parent_path = bot_config.graph.get_parent_path(node_id)
        
    #     subclass = ''
    #     for node in parent_path:
    #         subclass += node.class_name + '. '
        
    #     tbl_requests.subclass_append(bot_config.session, id_chat, subclass)


    def is_field_in_db(self, id_chat, field):
        ner_dict = tbl_requests.get_fields(bot_config.session, id_chat)
        if ner_dict is None or \
            field not in ner_dict.keys() or \
            ner_dict[field] is None or \
            ner_dict[field] == '':
            return False

        return True


    def get_empty_fields(self, class_, chat_id) -> None:
        """Проверка заполнения всех полей заявки

        Args:
            class_ (int): номер класса заявки

            chat_id (int): идентификатор чата в телеграмме
        
        Returns:
            tuple(bool, list[str]): 
        """
        print('get_empty_fields')
        ner_dict = tbl_requests.get_fields(bot_config.session, chat_id)
        class_fields =  bot_config.req_fields[str(class_)]
        empty_fields = []

        if ner_dict is None:
            return class_fields

        for i in class_fields:
            if len(ner_dict[i]) < 1 or ner_dict[i] == None:
                empty_fields.append(i)

        return empty_fields


    def clear_text(self, message: str) -> str:
        text = re.sub(r'\s+', ' ', message)
        text = number_extractor.replace_groups(text)
        text = text.strip()
        return text


    def add_new_user(self, id_user: int, id_chat: int, stage: int = 0):
        """Добавление пользователя в tbl_chat, tbl_user

        Args:
            id_user (int): идентификатор пользователя в телеграмме
            
            id_chat (int): идентификатор чата в телеграмме

            stage (int): номер сценария в графе
        """
        logger.info(f'Добавление пользователя {id_user} в БД')
        tbl_users.add(bot_config.session, id_user)
        tbl_chats.add(bot_config.session, id_chat, id_user, 'IDLE', stage)


    def get_all_request_fields(self, chat_id) -> dict:
        print('get_all_request_fields')
        request_fields = tbl_requests.get_fields(
            bot_config.session, chat_id)
        
        _class = tbl_requests.get_class(bot_config.session, chat_id)

        node = bot_config.graph.get_node_by_class_number(_class)

        if node is None:
            # TODO: обработка ситуации
            ...

        request_fields['_class'] = node.class_name

        subclass = tbl_requests.get_subclass(bot_config.session, chat_id)
        request_fields['subclass'] = subclass

        return request_fields


    def transition_into_node(self, node_name, id_chat, send_node_text = True):
        node = bot_config.graph.get_node_by_name(node_name)

        message_text = node.text

        if not send_node_text:
            message_text = '1'

        tbl_messages.add(bot_config.session,
                    id_chat = id_chat,
                    tg_id_message = 1, 
                    message_text = message_text, 
                    last_button_id = node.id,
                    time = datetime.now())

        buttons = utils.make_buttons(node)
        utils.send_message(id_chat, node.text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD)


    def get_messages(self, chat_id) -> dict:
        print('get_messages')
        ...


    def validate_input(self, in_type: str, msg: str) -> dict[str, Any]:
        if in_type not in self.type_correspondance.keys():
            logger.debug(f'Неизвестный тип поля "input_type": {in_type} type={type(in_type)}')
            return Checker.ok_dict()
        
        return self.type_correspondance[in_type](msg)


    def transition_into_node(self, node_name, id_chat, text = None):
        node = bot_config.graph.get_node_by_name(node_name)

        if text is None:
            text = node.text

        tbl_messages.add(bot_config.session,
                    id_chat = id_chat,
                    tg_id_message = 1, 
                    message_text = text, 
                    last_button_id = node.id,
                    time = datetime.now())
        
        buttons = utils.make_buttons(node)        
        utils.send_message(id_chat, text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD)


utils = Utils()