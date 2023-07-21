import sys
sys.path.insert(0, 'C:\\Users\\Professional\\Documents\\code\\chatbot\\src')

from telebot import types, TeleBot
from datetime import datetime
from make_graph import make_graph
import enum

from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
from db.crud import user_info, session_info, message_history


class Buttons(enum.Enum):
    return_button = 'Назад'
    full_list_button = 'Полный список'
    end_button = 'END'
    send_text_to_nn = 'Текст будет отправлен на обработку'
    output_full_list = 'Выведен полный список классов'


class Bot:
    def __init__(self):
        self.bot = TeleBot('5803330055:AAFuXwyJZOaMIzGdbuR8GEgNtNeyDeFtAkY')        
        self.graph, self.lst_nodes = make_graph('configs/classifier_old.json')
        
        self.INF = 1000
        self.MAX_CNT_BUTTOMS_ON_KEYBOARD = 3
        self.start_node_id = 0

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

        @self.bot.message_handler(commands=['start'])
        def start_handle(message: dict) -> None:
            self.start(message)


        @self.bot.message_handler(content_types=['text'])
        def get_get_text_messages_handel(message: dict) -> None:
            self.get_text_messages(message)
        
        self.bot.polling(none_stop=True, interval=0)


    def start(self, message : dict) -> None:
        user_id = message.from_user.id
        message_dt = self.message_datatime(message)

        # добавляем пользователя, если еще не добавляли
        user_info.add(self.session, user_id)

        # начинаем новую сессию
        session_info.add(self.session, 
                        start_time=message_dt, 
                        last_message_time=message_dt,
                        is_end=False,
                        user_id=user_id)

        # запоминаем, последнее сообщение - "start"
        message_history.add(self.session,
                            user_id=user_id, 
                            message_id=message.message_id, 
                            message_text=message.text, 
                            last_button_id=self.start_node_id,
                            time=message_dt)

        # получаем классы первого уровня
        buttons = self.make_buttons(self.lst_nodes[self.start_node_id])

        self.send_message(user_id, self.lst_nodes[self.start_node_id].text,
                          buttons, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


    def make_buttons(self, node):
        buttons = []
        for button_name in node.buttons:
            buttons.append(button_name)
        return buttons


    def send_message(self, 
                     user_id: int, 
                     message_text: str, 
                     buttons: list[str],
                     cur_cnt_buttons_on_kb=3,
                     add_return_buttun=True):
        
        # редактировать добавление кнопок
        all_buttons_cnt = cur_cnt_buttons_on_kb

        if add_return_buttun:
            buttons.append(Buttons.return_button.value)
            all_buttons_cnt += 1

        # выводим кнопку "полный список", если она не была нажата 
        # и количество кнопок больше допустимого
        if cur_cnt_buttons_on_kb != self.INF and \
            cur_cnt_buttons_on_kb < len(buttons) - 1:
            buttons.append(Buttons.full_list_button.value)
            all_buttons_cnt += 1
            buttons = buttons[:all_buttons_cnt]

        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(*buttons)
        self.bot.send_message(user_id, message_text, reply_markup=markup)


    def message_datatime(self, message: dict) -> datetime:
        dt = datetime.fromtimestamp(message.date)
        return dt


    def get_cur_node_by_text(self, text, user_id):
        last_button_id = message_history.get_last_button_id(self.session, user_id)

        if text == 'Назад':
            # получаем id предыдущей кнопки
            parent_node = self.lst_nodes[last_button_id]
            
            # если до этого была выбрана терминальная вершина, 
            # то надо вернуться на два шага назад
            if parent_node.node_type == 'END':
                grandpa_node = self.lst_nodes[parent_node.parent_id]
                parent_node = self.lst_nodes[grandpa_node.parent_id]
            
            parent_id = parent_node.parent_id
            
            # получаем объект предыдущей кнопки
            if parent_id != -1:
                return self.lst_nodes[self.lst_nodes[last_button_id].parent_id], self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
            return self.lst_nodes[0], self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
        
        if text == 'Полный список':
            # получаем кнопку, которая была выбрана 
            # на предыдущем шаге
            return self.lst_nodes[last_button_id], self.INF, last_button_id

        # поиск выбранного класса (кнопки) в графе
        for key in self.graph.keys():
            if self.lst_nodes[key].class_name == text:
                return self.lst_nodes[key], self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
        
        # если вершина не была найдена в ключах графа, 
        # значит она терминальная, 
        # обрабатываем такие вершины отдельно
        for _, node in self.lst_nodes.items():
            if node.class_name == text:
                # запоминаем, какую кнопку выбрал пользователь
                return node, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id
        
        return None, self.MAX_CNT_BUTTOMS_ON_KEYBOARD, last_button_id


    def get_text_messages(self, message: dict) -> None:
        cur_node = None
        cur_cnt_buttons_on_kb = self.MAX_CNT_BUTTOMS_ON_KEYBOARD
        user_id = message.from_user.id

        cur_node, cur_cnt_buttons_on_kb, last_buton_id = self.get_cur_node_by_text(message_text, user_id)

        # если был введен текст, 
        # а не выбрана кнопка
        if cur_node is None:
            message_history.add(self.session, 
                    user_id=user_id, 
                    message_id=message.message_id, 
                    message_text=message.text, 
                    last_button_id=last_buton_id,
                    time=self.message_datatime(message))

            self.send_message(user_id, Buttons.send_text_to_nn.value, [], cur_cnt_buttons_on_kb, False)
            return

        message_history.add(self.session, 
                            user_id=user_id, 
                            message_id=message.message_id, 
                            message_text=message.text, 
                            last_button_id=cur_node.id,
                            time=self.message_datatime(message))        

        # если пришли в терминальную кнопку, 
        # переходим к следующему сценарию
        if cur_node.node_type == Buttons.end_button.value:
            message_text = f'Класс вопроса {cur_node.class_name}'
            self.send_message(user_id, message_text, [], cur_cnt_buttons_on_kb, True)
            return
        
        # находимся в классификации, 
        # выводим следующий уровень классификации
        # buttons = []
        # message_text = ''
        # cnt_buttons = 0
        # for button_name in cur_node.buttons:
        #     buttons.append(button_name)
        #     cnt_buttons += 1
        #     if cnt_buttons >= cur_cnt_buttons_on_kb:
        #         break

        buttons = self.make_buttons(cur_node)

        if cur_cnt_buttons_on_kb != self.INF:
            message_text = cur_node.text
        else:
            message_text = Buttons.output_full_list.value
        
        self.send_message(user_id, message_text, buttons, cur_cnt_buttons_on_kb, True)


bot = Bot()