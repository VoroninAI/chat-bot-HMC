import sys
from datetime import datetime
import re
from telebot import types

sys.path.insert(0, 'C:\\Users\\Professional\\Documents\\code\\chatbot\\src')

from libs.config import Buttons, bot_config
from graph import Node
from db.crud import tbl_messages, tbl_chats, tbl_requests, tbl_users
from libs.number_extractor.extractor import number_extractor
from libs import *


class Utils:
    def send_message(self, 
                     user_id: int, 
                     message_text: str, 
                     buttons: list[str],
                     cur_cnt_buttons_on_kb=3,
                     add_return_buttun=True) -> None:
        """Формирование итогового списка кнопок и 
        отправка его вместе с текстом сообщения.

        Args:
            user_id (int): идентификатор пользователя, 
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
            cur_cnt_buttons_on_kb < len(buttons):

            # выводим только часть кнопок
            buttons = buttons[:cur_cnt_buttons_on_kb]
            # добавляем кнопку "полный список"
            buttons.append(Buttons.full_list_button.value)

        if add_return_buttun:
            buttons.append(Buttons.return_button.value)

        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(*buttons)

        bot_config.bot.send_message(user_id, message_text, reply_markup=markup)


    def message_datatime(self, message: dict) -> datetime:
        """Преобразование даты и времени 
        сообщения к типу datetime

        Args:
            message (dict): объект сообщения

        Returns:
            datetime: дата и время сообщения в типе datetime
        """
        print('message_datatime')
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
        print('make_buttons')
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

            user_id (int): идентификатор пользователя в телеграмме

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


    def next_sheme(self, message, node_id):
        """Переход к следующему сценарию. 
        Если все сценарии пройдены, переходим к отправке заявки.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        print('next_sheme')
        cnt_buttoms_on_kb = bot_config.MAX_CNT_BUTTOMS_ON_KEYBOARD
        user_id = message.from_user.id
        id_chat = message.chat.id
        cur_sheme_in_graph = tbl_chats.get_stage(bot_config.session, id_chat)
        
        # если сценарий классификации завершен
        if cur_sheme_in_graph == 0:
            self.remember_subclass(node_id, id_chat)

        # переход к следующему сценарию
        cur_sheme_in_graph += 1
        new_start_node = bot_config.graph.next_sheme(cur_sheme_in_graph)
        tbl_chats.set_stage(bot_config.session, id_chat, cur_sheme_in_graph)
        
        # прошли все сценарии, 
        # отправляем заявку в росквартал
        if new_start_node is None:
            print('отправка заявки')
            self.send_message(user_id, 'Отправка заявки в росквартал', [], 0, False)
            ...
            # TODO: отправка заявки в росквартал
            # chat.stage = 0 in db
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

        self.send_message(user_id, message_text, buttons, cnt_buttoms_on_kb, True)


    def remember_subclass(self, node_id, id_chat):
        print('remember_subclass')
        parent_path = bot_config.graph.get_parent_path(node_id)
        
        subclass = ''
        for node in parent_path:
            subclass += node.class_name + '. '
        
        tbl_requests.subclass_append(bot_config.session, id_chat, subclass)


    def is_field_in_db(self, id_chat, field):
        print('is_field_in_db')
        ner_dict = tbl_requests.get_request_by_id_chat(bot_config.session, id_chat)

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
        ner_dict = tbl_requests.get_request_by_id_chat(bot_config.session, chat_id)
        class_fields =  bot_config.req_fields[str(class_)]
        empty_fields = []

        if ner_dict is None:
            return class_fields
        
        # if class_ == 5:
        #     for i in  class_fields[:-3]:
        #         if len(ner_dict[i]) < 1 or ner_dict[i] == None:
        #             empty_fields.append(i)

        #     if ner_dict['hot_water'] == None and \
        #        ner_dict['cold_water'] == None and \
        #        ner_dict['electricity'] == None:
        #         empty_fields.append('hot_water')
        #         empty_fields.append('cold_water')
        #         empty_fields.append('electricity')
            
        #     return empty_fields
        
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


    def add_new_user(self, user_id, chat_id, stage = None):
        print('add_new_user')
        # добавляем пользователя, если еще не добавляли
        tbl_users.add(bot_config.session, user_id)
        tbl_chats.add(bot_config.session, chat_id, user_id, 'IDLE', stage)


    def send_request(self, user_id, chat_id):
        """
        Отправка заявки в модуль управления данными.
        Вывод пользователю сообщения, от том что заявка отправлена,
        вывод номера заявки и предложения начать новый диалог.
        """
        print('send_request')
        # utils.get_empty_fields(class_, chat_id)
        # TODO: 
        check_request_verification_form(user_id, chat_id)
        return
        
        # send
        reply_message = "Заявка сформирована и отправлена в Росквартал."
        utils.send_message(user_id, reply_message)

utils = Utils()