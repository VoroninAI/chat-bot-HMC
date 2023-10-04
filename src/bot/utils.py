import sys
from datetime import datetime
import re
import enum
import json
from telebot import types

from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL

sys.path.insert(0, 'C:\\Users\\Professional\\Documents\\code\\chatbot\\src')

from graph import Node, Graph
from db.crud import tbl_messages, tbl_chats, tbl_requests
from number_extractor.extractor import number_extractor


class Buttons(enum.Enum):
    return_button = 'Назад'
    full_list_button = 'Полный список'
    end_button = 'END'
    send_text_to_nn = 'Текст будет отправлен на обработку'
    output_full_list = 'Выведен полный список классов'


class Utils:
    def __init__(self):
        self.INF = 1000
        self.MAX_CNT_BUTTOMS_ON_KEYBOARD = 3

        self.start_node_id = 0
        self.graph = Graph()
        self.graph.make_graph_by_configs(["./configs/classifier.json", 
                                          "./configs/personal_data.json"])
        
        with open('./configs/required_fields_by_class.json', encoding="utf-8") as f:
            self.required_fields = json.load(f)

        with open('./configs/node_by_fields.json', encoding="utf-8") as f:
            self.node_by_field = json.load(f)

        url = URL.create(
            drivername="postgresql",
            username="postgres",
            password='postgres',
            port='5433',
            host="localhost",
            database="postgres"
        )
        engine = create_engine(url)
        self.session = sessionmaker(bind=engine)


    def send_message(self, 
                     bot,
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
        # выводим кнопку "полный список", если она не была нажата 
        # и количество кнопок больше допустимого
        if cur_cnt_buttons_on_kb != self.INF and \
            cur_cnt_buttons_on_kb < len(buttons):

            # выводим только часть кнопок
            buttons = buttons[:cur_cnt_buttons_on_kb]
            # добавляем кнопку "полный список"
            buttons.append(Buttons.full_list_button.value)

        if add_return_buttun:
            buttons.append(Buttons.return_button.value)

        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(*buttons)

        bot.send_message(user_id, message_text, reply_markup=markup)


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

            user_id (int): идентификатор пользователя в телеграмме

        Returns:
            tuple(Node, int, int): вершина графа, 
            количество кнопок для вывода, id предыдушей кнопки
        """
        last_button_id = tbl_messages.get_last_button_id(self.session, id_chat)

        if text == 'Назад':
            # получаем id предыдущей кнопки
            parent_node = self.graph.get_node_by_id(last_button_id)
            
            # если до этого была выбрана терминальная вершина, 
            # то надо вернуться на два шага назад
            if parent_node.node_type == 'END':
                parent_node = self.graph.get_node_by_id(parent_node.parent_id)
                return parent_node, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
                
            # если дважды нажали кнопку "назад", last_button будет текущей кнопкой, 
            # надо дважды подняться по предкам
            if last_button_id == parent_node.id:
                parent_node = self.graph.get_node_by_id(parent_node.parent_id)
                return parent_node, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id

            # получаем объект предыдущей кнопки, 
            # если не находимся в кнопке start
            if parent_node.parent_id != -1:
                return parent_node, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
            
            cur_node = self.graph.get_node_by_id(self.start_node_id)
            return cur_node, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
        
        if text == 'Полный список':
            # получаем кнопку, которая была выбрана 
            # на предыдущем шаге
            return self.graph.get_node_by_id(last_button_id), self.INF, last_button_id

        # поиск вершины  в графе
        for _, node in self.graph.lst_nodes.items():
            if node.class_name == text:
                # запоминаем, какую кнопку выбрал пользователь
                return node, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
        
        return None, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id


    def next_sheme(self, bot, message, node_id):
        """Переход к следующему сценарию. 
        Если все сценарии пройдены, переходим к отправке заявки.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        cnt_buttoms_on_kb = self.MAX_CNT_BUTTOMS_ON_KEYBOARD
        user_id = message.from_user.id
        id_chat = message.chat.id
        cur_sheme_in_graph = tbl_chats.get_stage(self.session, id_chat)

        # если сценарий классификации завершен
        if cur_sheme_in_graph == 0:
            self.remember_subclass(node_id, id_chat)

        # переход к следующему сценарию
        cur_sheme_in_graph += 1
        new_start_node = self.graph.next_sheme(cur_sheme_in_graph)
        tbl_chats.set_stage(self.session, id_chat, cur_sheme_in_graph)

        # прошли все сценарии, 
        # отправляем заявку в росквартал
        if new_start_node is None:
            self.send_message(bot,  user_id, 'Отправка заявки в росквартал', [], 0, False)
            ...
            # TODO: отправка заявки в росквартал
            # chat.stage = 0 in db
            return

        tbl_messages.add(self.session,
                         id_chat = id_chat,
                         tg_id_message = message.message_id,
                         message_text = new_start_node.text,
                         last_button_id = new_start_node.id,
                         time = self.message_datatime(message))    

        # если находимся в вершине которую нужно пропустить 
        # (вершина со списком вопросов вместо кнопок),
        # переходим в следующую вершину
        if new_start_node.node_type == 'SKIP':
            new_start_node = self.graph.get_child_node(new_start_node.id)
            tbl_messages.add(self.session, 
                             id_chat = id_chat, 
                             tg_id_message = message.message_id, 
                             message_text = new_start_node.text,
                             last_button_id = new_start_node.id,
                             time = self.message_datatime(message)) 

        buttons = self.make_buttons(new_start_node)
        message_text = new_start_node.text

        self.send_message(bot, user_id, message_text, buttons, cnt_buttoms_on_kb, True)


    def remember_subclass(self, node_id, id_chat):
        parent_path = self.graph.get_parent_path(node_id)
        
        subclass = ''
        for node in parent_path:
            subclass += node.text + '. '
        
        tbl_requests.set_subclass(self.session, id_chat, subclass)


    def is_field_in_db(self, id_chat, field):
        ner_dict = tbl_requests.get_request_by_id_chat(self.session, id_chat)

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
        ner_dict = tbl_requests.get_request_by_id_chat(self.session, chat_id)
        class_fields =  self.req_fields[str(class_)]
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
        text = re.sub(r'\s+', ' ', message)
        text = number_extractor.replace_groups(text)
        text = text.strip()
        return text


utils = Utils()