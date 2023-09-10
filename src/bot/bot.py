import sys
sys.path.insert(0, 'C:\\Users\\Professional\\Documents\\code\\chatbot\\src')
import uuid

from telebot import types, TeleBot
from datetime import datetime
from make_graph import Graph, Node
import enum
import pika

from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
from db.crud import user_info, session_info, message_history
from rabbitmq import RabbitMQ
from threading import Thread


class Buttons(enum.Enum):
    return_button = 'Назад'
    full_list_button = 'Полный список'
    end_button = 'END'
    send_text_to_nn = 'Текст будет отправлен на обработку'
    output_full_list = 'Выведен полный список классов'


VERIFICATION_STARTED = False

class Bot:
    def __init__(self):
        self.bot = TeleBot('5803330055:AAFuXwyJZOaMIzGdbuR8GEgNtNeyDeFtAkY')        
        self.graph = Graph()
        self.graph.make_graph_by_configs(["configs/classifier.json", 
                                          "configs/personal_data.json"]) 
        self.INF = 1000
        self.MAX_CNT_BUTTOMS_ON_KEYBOARD = 3
        self.start_node_id = 0
        self.verification_started = False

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
        
        self.rabbitmq = RabbitMQ()

        @self.bot.message_handler(commands=['start'])
        def start_handle(message: dict) -> None:
            self.start(message)


        @self.bot.message_handler(content_types=['text'])
        def get_get_text_messages_handel(message: dict) -> None:
            self.get_text_messages(message)
        

        @self.bot.callback_query_handler(func=lambda call: True)
        def text_class_verification_answer_handler_1(call):
            self.text_class_verification_answer_handler(call)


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
        print(f'{message_text=}')
        
        # находим состояние, в котором находится диалог ранее
        cur_node, cur_cnt_buttons_on_kb, last_button_id = self.get_cur_node_by_text(message_text, user_id)
        
        # если был введен текст, а не выбрана кнопка
        if cur_node is None:
            self.text_handler(message, last_button_id, cur_cnt_buttons_on_kb)
            return 

        # если пришли в терминальную вершину,
        # переходим к следующему сценарию
        elif cur_node.node_type == Buttons.end_button.value:
            self.next_sheme(message)
            return
        
        self.button_handler(message, cur_node, cur_cnt_buttons_on_kb)


    def text_handler(self, message, last_button_id, cur_cnt_buttons_on_kb) -> None:
        """Обработка текстовых сообщений. 
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            last_button_id (int): id последней нажатой кнопки

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        user_id = message.from_user.id
    
        message_history.add(self.session, 
                            user_id=user_id, 
                            message_id=message.message_id, 
                            message_text=message.text, 
                            last_button_id=last_button_id,
                            time=self.message_datatime(message))

        last_node = self.graph.get_node_by_id(last_button_id)

        # self.neural_handler(message.text, last_node.input_type, user_id)
        self.neural_handler(message)

        # если было подтверждение класса, переходим в нужное состояние
        if self.verification_started:
            self.verification_started = False
            return

        # находим последнее состояние
        # и переходим в следующее
        child_node = self.graph.get_child_node(last_button_id)
        
        # пришли в терминальную вершину,
        # переход к следующему сценарию
        if child_node is None:
            self.next_sheme(message)
            return

        # находимся в середине сценария, 
        # продолжаем сценарий по кнопкам
        self.button_handler(message, child_node, cur_cnt_buttons_on_kb)


    def button_handler(self, message, cur_node, cur_cnt_buttons_on_kb) -> None:
        """Обработка кнопок. 
        Текстовое сообщение отправляется на нейросетевую обработку.
        После находим последнее состояние, в котором были, продолжаем диалог.

        Args:
            message (dict): объект сообщения, полученный из телеграмма

            cur_node (Node): вешина (состояние диалога), в котором находимся

            cur_cnt_buttons_on_kb (int): количество кнопок на клавиатуре
        """
        user_id = message.from_user.id
        message_text = message.text

        # запоминаем последнее состояние диалога
        message_history.add(self.session, 
                            user_id=user_id, 
                            message_id=message.message_id, 
                            message_text=message.text, 
                            last_button_id=cur_node.id,
                            time=self.message_datatime(message))

        # вершина, которая не содержит кнопок, 
        # вместо этого список вопросов
        if cur_node.node_type == 'SKIP':
            # пропускаем эту вершину, переходим к списку вопросов
            cur_node = self.graph.get_child_node(cur_node.id)
            message_history.add(self.session, 
                            user_id=user_id, 
                            message_id=message.message_id, 
                            message_text=message.text, 
                            last_button_id=cur_node.id,
                            time=self.message_datatime(message))

        # выводим следующий уровень классификации
        buttons = self.make_buttons(cur_node)

        if cur_cnt_buttons_on_kb != self.INF:
            message_text = cur_node.text
        else:
            # вывод полного списка кнопок
            message_text = Buttons.output_full_list.value
        
        add_return_button = True
        if cur_node.id == self.start_node_id:
            add_return_button = False

        self.send_message(user_id, message_text, buttons, cur_cnt_buttons_on_kb, add_return_button)


    def next_sheme(self, message):
        """Переход к следующему сценарию. 
        Если все сценарии пройдены, переходим к отправке заявки.

        Args:
            message (dict): объект сообщения, полученный из телеграмма
        """
        cnt_buttoms_on_kb = self.MAX_CNT_BUTTOMS_ON_KEYBOARD
        user_id = message.from_user.id 
        new_start_node = self.graph.next_sheme()

        # прошли все сценарии, 
        # отправляем заявку в росквартал
        if new_start_node is None:
            cnt_buttoms_on_kb = 0
            self.send_message(user_id, 'Отправка заявки в росквартал', [], 0, False)
            ...
            # TODO: отправка заявки в росквартал
            return
        
        message_history.add(self.session, 
                        user_id=user_id, 
                        message_id=message.message_id, 
                        message_text=new_start_node.text,
                        last_button_id=new_start_node.id,
                        time=self.message_datatime(message))        

        # если находимся в вершине которую нужно пропустить 
        # (вершина со списком вопросов вместо кнопок),
        # переходим в следующую вершину
        if new_start_node.node_type == 'SKIP':
            new_start_node = self.graph.get_child_node(new_start_node.id)
            message_history.add(self.session, 
                                user_id=user_id, 
                                message_id=message.message_id, 
                                message_text=new_start_node.text,
                                last_button_id=new_start_node.id,
                                time=self.message_datatime(message)) 

        buttons = self.make_buttons(new_start_node)
        message_text = new_start_node.text

        self.send_message(user_id, message_text, buttons, cnt_buttoms_on_kb, True)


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


    def check_request(self):
        """
        Вывод всех полей заявки, запрос у пользователя
        на подтверждение верности заполненых полей 
        с вариантами ответа “Да”/”Нет”. 
        Если “Да”, отправка в РосКвартал. 
        Если “Нет” предложить редактировать поля заявки.
        """
        ...

        # TODO: составление текста сообщения с полями заявки

        # TODO: отправка сообщение с заполнеными полями заявки 
        # на подтверждение у пользователя???????? 
        # Вопрос: "Кореектно ли заполнены все поля?"
        # С вариантами ответа "Да"/"Нет"

        # TODO: Если ответ "Да", return

        # TODO: Если "Нет", предложить кнопки с названиями полей, 
        # которые надо редактировать??????


    def send_request(self):
        """
        Отправка заявки в модуль управления данными.
        Вывод пользователю сообщения, от том что заявка отправлена,
        вывод номера заявки и предложения начать новый диалог.
        """
        ...

        # TODO: check_request

        # TODO: 
 

    def neural_handler(self, message) -> None:
        """Интеллектуальная обработка текста.
        Отправка текста на классификацию и извлечение именнованных сущностей.
        Валидация именованных сущностей, запись их в БД.
        Сопоставление класса, полученного от нейросетевого модуля с вершиной графа, запись его в БД.
        В БД записываем состояние, чтобы потом можно было с него продолжить диалог.

        Args:
            text (str): текст сообщения для классификации и NER
        """        
        # TODO: get class from db
        m_class = None

        # тело запроса на именнованные сущности
        ner_data = {
            "ticket_id": str(uuid.uuid4()),
            "cmd": 'ner',
            "params": message.text}
        
        # внесение запроса в очередь
        self.rabbitmq.insert_request(data=str(ner_data))

        # в случае если мы не имеем данных о классе
        if m_class is not None:
            cls_data = {
                "ticket_id": str(uuid.uuid4()),
                "cmd": 'cls',
                "params": message.text}
            
            # внесение запроса в очередь
            self.rabbitmq.insert_request(data=str(cls_data))

        # TODO: wait for tasks to complete? (Миша)

        # TODO: вызвать валидацию полей (NER) (Никита)

        # TODO: обновить поле fields в tblRequests (Никита)
        # если совпадают, то записываем в БД, иначе нет
        self.text_class_verification_form(message, m_class)


    def text_class_verification_form(self, message, text_class) -> None:
        """Вывод формы для подтверждения класса текста

        Args:
            text_class (str): название класса текста
        """
        self.verification_started = True
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("Да", callback_data='yes'),
            types.InlineKeyboardButton("Нет", callback_data='no'))
        
        self.bot.send_message(message.from_user.id, f'Вы хотите сообщить о проблеме класса: {text_class}?', reply_markup=markup)
        self.bot.register_next_step_handler(message, self.text_class_verification_answer_handler)


    def text_class_verification_answer_handler(self, call):
        if call.data == 'yes':
            # запись класса в БД, переход в нужное состояние
            ...
        if call.data == 'no':
            # редактирование класса
            ...


#
def request_callback(self, ch: pika.adapters.blocking_connection.BlockingChannel,
        method: pika.spec.Basic.Deliver, properties: pika.spec.BasicProperties, 
        body: bytes) -> None:
    # TODO
    pass

####################
#### BOT STARTUP ###
####################

# Обработчик действий пользователя
# в tg-чате с ботом
TG_HANDLER = Bot()

# Соединение для отправки данных в rabbitmq-очереди
RMQ_SENDER = RabbitMQ()
RMQ_SENDER.try_to_establish_rabbitmq_connect()

# Соединение для получения данных из rabbitmq-очередей
RMQ_RECIEVER = RabbitMQ()
RMQ_SENDER.try_to_establish_rabbitmq_connect(RMQ_RECIEVER.RESPONSE_Q_NAME, 
                                             request_callback)

#### CHILD THREAD
# Инициализация отдельного потока 
# для ожидания новых данных 
# в прослушиваемой rabbitmq-очереди
thread = Thread(target=RMQ_RECIEVER.channel.start_consuming)

# FORK
thread.start()

#### PARENT THREAD
# Захват действий пользоватля
# в telegram-чате c ботом
TG_HANDLER.bot.polling(none_stop=True, interval=0)

# Слияние дочернего потока
# в родительский
thread.join()
