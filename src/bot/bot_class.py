import sys
sys.path.insert(0, 'C:\\Users\\Professional\\Documents\\code\\chatbot\\src')

from telebot import types, TeleBot
from datetime import datetime
from make_graph import Graph, Node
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
        self.graph = Graph()
        self.graph.make_graph_by_configs(["configs/classifier.json", 
                                          "configs/personal_data.json"]) 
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
        """Обработка кнопки "start". Выводится приветственное 
        сообщение и кнопки с первым уровнем классификации.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """

        user_id = message.from_user.id
        message_dt = self.message_datatime(message)

        # добавляем пользователя, если еще не добавляли
        user_info.add(self.session, user_id)

        # начинаем новую сессию
        session_info.add(self.session, 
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

        # получаем классы (кнопки) первого уровня
        start_node = self.graph.get_node_by_id(self.start_node_id)
        buttons = self.make_buttons(start_node)

        self.send_message(user_id, start_node.text, buttons, 
                          self.MAX_CNT_BUTTOMS_ON_KEYBOARD, False)


    def get_text_messages(self, message: dict) -> None:
        """Обработка сообщений

        Args:
            message (dict): объект сообщения
        """
        cur_cnt_buttons_on_kb = self.MAX_CNT_BUTTOMS_ON_KEYBOARD
        user_id = message.from_user.id
        message_text = message.text

        # находим состояние, в котором находится диалог
        cur_node, cur_cnt_buttons_on_kb, last_buton_id = self.get_cur_node_by_text(message_text, user_id)
        
        # если был введен текст, а не выбрана кнопка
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
            
            # new_start_node = self.graph.next_sheme()
            
            # if new_start_node.node_type == 'SKIP':


            # message_history.add(self.session, 
            #                 user_id=user_id, 
            #                 message_id=message.message_id, 
            #                 message_text=new_start_node.text, 
            #                 last_button_id=new_start_node.id,
            #                 time=self.message_datatime(message))        
            

            # buttons = self.make_buttons(new_start_node)
            # print(buttons)
            # self.send_message(user_id, new_start_node.text, buttons, cur_cnt_buttons_on_kb, False)
            return
        
        # находимся в классификации, 
        # выводим следующий уровень классификации
        buttons = self.make_buttons(cur_node)

        if cur_cnt_buttons_on_kb != self.INF:
            message_text = cur_node.text
        else:
            message_text = Buttons.output_full_list.value
        
        add_return_button = True
        if cur_node.id == self.start_node_id:
            add_return_button = False

        self.send_message(user_id, message_text, buttons, cur_cnt_buttons_on_kb, add_return_button)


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

        # выводим кнопку "полный список", если она не была нажата 
        # и количество кнопок больше допустимого
        if cur_cnt_buttons_on_kb != self.INF and \
            cur_cnt_buttons_on_kb < len(buttons):

            # выводим только часть кнопок
            buttons = buttons[:cur_cnt_buttons_on_kb]
            # добавляем кнопку "полный список"
            buttons.append(Buttons.full_list_button.value)

        # добавляем кнопку "Назад" при необходимости
        if add_return_buttun:
            buttons.append(Buttons.return_button.value)
        
        # отправляем сообщение и выводим кнопки
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add(*buttons)


        self.bot.send_message(user_id, message_text, reply_markup=markup)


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


    def get_cur_node_by_text(self, text: str, user_id: int):
        """Поиск состояния (вершины графа) по тексту сообщения

        Args:
            text (str): текст сообщения

            user_id (int): идентификатор пользователя в телеграмме

        Returns:
            tuple(Node, int, int): вершина графа, 
            количество кнопок для вывода, id предыдушей кнопки
        """
        last_button_id = message_history.get_last_button_id(self.session, user_id)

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


bot = Bot()