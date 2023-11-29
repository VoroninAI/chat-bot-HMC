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
    def ok_dict() -> dict[str, Any]:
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
            "SCORE": Checker.numbers,
            "ENTRANCE": Checker.numbers,
        }


    def send_message(self, 
                     id_user: int, 
                     message_text: str, 
                     buttons: list[str],
                     cur_cnt_buttons_on_kb=3,
                     add_return_buttun=True) -> None:
        """Формирование итогового списка кнопок и 
        отправка его вместе с текстом сообщения.

        Args:
            id_user (int): идентификатор пользователя, 
            которому отправляем сообщение
            
            message_text (str): текст сообщения

            buttons (list[str]): полный список кнопок для отправки

            cur_cnt_buttons_on_kb (int, optional): количество кнопок 
            для вывода без учета "сопутствующих" кнопок. Defaults to 3.

            add_return_buttun (bool, optional): флаг, показывающий добавлять
            кнопку "Назад" или нет. Defaults to True.
        """
        print('send_message')
        # выводим кнопку "полный список", если она не была нажата 
        # и количество кнопок больше допустимого
        if cur_cnt_buttons_on_kb != bot_config.INF and \
            cur_cnt_buttons_on_kb < len(buttons) - 1:

            # выводим только часть кнопок
            buttons = buttons[:cur_cnt_buttons_on_kb]
            # добавляем кнопку "полный список"
            buttons.append(Buttons.full_list_button.value)

        # if add_return_buttun:
        #     buttons.append(Buttons.return_button.value)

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


    def get_cur_node_by_text(self, text: str, id_chat: int):
        """Поиск состояния (вершины графа) по тексту сообщения

        Args:
            text (str): текст сообщения

            id_user (int): идентификатор пользователя в телеграмме

        Returns:
            tuple(Node, int, int): вершина графа, 
            количество кнопок для вывода, id предыдушей кнопки
        """
        print('get_cur_node_by_text')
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


    def next_sheme(self, message, node_id = None):
        """Переход к следующему сценарию. 
        Если все сценарии пройдены, переходим к отправке заявки.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        print('next_sheme')
        cnt_buttoms_on_kb = bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD
        id_user = message.from_user.id
        id_chat = message.chat.id
        cur_sheme_in_graph = tbl_chats.get_stage(bot_config.session, id_chat)

        # переход к следующему сценарию
        cur_sheme_in_graph += 1
        new_start_node = bot_config.graph.next_sheme(cur_sheme_in_graph)
        tbl_chats.set_stage(bot_config.session, id_chat, cur_sheme_in_graph)
        from .verification_forms.check_request import check_request_verification_form

        # прошли все сценарии, 
        # отправляем заявку в росквартал
        if new_start_node is None:
            check_request_verification_form(id_user, id_chat, message)
            # TODO: chat.stage = 0 in db
            return

        # пропускаем вопросы, ответы на которые уже в БД
        new_start_node, is_node_changed = self.skip_non_empty_fields(new_start_node, id_chat)

        if is_node_changed:
            # прошли все сценарии
            if new_start_node is None:
                check_request_verification_form(id_user, id_chat, message)
                return

        if new_start_node.class_name == 'город':
            from .verification_forms.choose_address import choose_address_verification_form
            choose_address_verification_form(id_user, message, new_start_node)
            return

        tbl_messages.add(bot_config.session,
                         id_chat = id_chat,
                         tg_id_message = message.message_id,
                         message_text = new_start_node.text,
                         last_button_id = new_start_node.id,
                         time = self.message_datatime(message))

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
                             time = self.message_datatime(message)) 
        buttons = self.make_buttons(new_start_node)
        message_text = new_start_node.text

        self.send_message(id_user, message_text, buttons, cnt_buttoms_on_kb, True)


    def skip_non_empty_fields(self, node, id_chat):
        print('skip_non_empty_fields')
        if node is None:
            return node, False

        is_node_changed = False

        if node.db_field_name in bot_config.fields_system_names.keys() or \
           node.node_type == 'SKIP':  

            while not node is None and \
                 ((node.db_field_name in bot_config.fields_system_names.keys() and\
                 utils.is_field_in_db(id_chat, node.db_field_name)) or \
                 node.node_type == 'SKIP'):            
                
                node = bot_config.graph.get_child_node(node.id)
                is_node_changed = True

        return node, is_node_changed


    def remember_subclass(self, node_id, id_chat):
        print('remember_subclass')
        parent_path = bot_config.graph.get_parent_path(node_id)
        
        subclass = ''
        for node in parent_path:
            subclass += node.class_name + '. '
        
        tbl_requests.subclass_append(bot_config.session, id_chat, subclass)


    def is_field_in_db(self, id_chat, field):
        print('is_field_in_db')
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
        print('clear_text')
        text = re.sub(r'\s+', ' ', message)
        text = number_extractor.replace_groups(text)
        text = text.strip()
        return text


    def add_new_user(self, id_user, chat_id, stage = None):
        print('add_new_user')
        # добавляем пользователя, если еще не добавляли
        tbl_users.add(bot_config.session, id_user)
        tbl_chats.add(bot_config.session, chat_id, id_user, 'IDLE', stage)


    def get_all_request_fields(self, chat_id) -> dict:
        print('get_all_request_fields')
        request_fields = tbl_requests.get_fields(
            bot_config.session, chat_id)
        
        _class = tbl_requests.get_class(bot_config.session, chat_id)

        node = bot_config.graph.get_node_by_class_number(_class)
        request_fields['_class'] = node.class_name

        subclass = tbl_requests.get_subclass(bot_config.session, chat_id)
        request_fields['subclass'] = subclass

        return request_fields
    
    def get_messages(self, chat_id) -> dict:
        print('get_messages')
        ...


    def validate_input(self, in_type: str, msg: str) -> dict[str, Any]:
        if in_type not in self.type_correspondance.keys():
            logger.debug(f'Неизвестный тип поля "input_type": {in_type} type={type(in_type)}')
            return Checker.ok_dict()
        
        return self.type_correspondance[in_type](msg)


    def transition_into_node(self, node_name, id_chat):
        node = bot_config.graph.get_node_by_name(node_name)

        tbl_messages.add(bot_config.session,
                    id_chat = id_chat,
                    tg_id_message = 1, 
                    message_text = node.text, 
                    last_button_id = node.id,
                    time = datetime.now())
        
        buttons = utils.make_buttons(node)        
        utils.send_message(id_chat, node.text, buttons, bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)

utils = Utils()