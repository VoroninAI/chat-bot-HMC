import telebot
from telebot import types
from make_graph import make_graph
from datetime import datetime
import sys
sys.path.insert(0, 'C:\\Users\\Professional\\Documents\\code\\chatbot\\src')
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
from db.crud import user_info, session_info, message_history


url = URL.create(
    drivername="postgresql",
    username="postgres",
    password='postgres',
    port='5433',
    host="localhost",
    database="postgres"
)

engine = create_engine(url)
Session = sessionmaker(bind=engine)
bot = telebot.TeleBot('5803330055:AAFuXwyJZOaMIzGdbuR8GEgNtNeyDeFtAkY')
graph, lst_nodes = make_graph('configs/classifier_old.json')
INF = 1000
CNT_BUTTOMS_ON_KEYBOARD = 3


def message_datatime(message: dict):
    dt = datetime.fromtimestamp(message.date)
    return dt


@bot.message_handler(commands=['start'])
def start(message : dict):
    start_node_id = 0
    user_id = message.from_user.id
    message_dt = message_datatime(message)

    # добавляем пользователя, если еще не добавляли
    user_info.add(Session, user_id)

    # начинаем новую сессию
    session_info.add(Session, start_time=message_dt, 
                     last_message_time=message_dt,
                     is_end=False,
                     user_id=user_id)

    # запоминаем, последнее сообщение - "start"
    message_history.add(Session,
                        user_id=user_id, 
                        message_id=message.message_id, 
                        message_text=message.text, 
                        last_buttom_id=start_node_id,
                        time=message_dt)

    markup = types.ReplyKeyboardMarkup()
    cnt_buttoms = 0

    # вывод первого уровня классов
    for cur_node_id in graph[start_node_id]:
        buttom_text = lst_nodes[cur_node_id].class_name
        btn = types.KeyboardButton(buttom_text)
        markup.add(btn)
        cnt_buttoms += 1
        if cnt_buttoms >= CNT_BUTTOMS_ON_KEYBOARD:
            break
    
    btn = types.KeyboardButton('Полный список')
    markup.add(btn)
    # вывод приветственного сообщения
    bot.send_message(message.from_user.id, lst_nodes[start_node_id].text, reply_markup=markup)


def find_node_by_text(message_text, last_buttom):
    cur_node = None

    if message_text == 'Назад':
        # получаем id предыдущей кнопки
        parent_node = lst_nodes[last_buttom]
        
        # если до этого была выбрана терминальная вершина, 
        # то надо вернуться на два шага назад
        if parent_node.node_type == 'END':
            grandpa_node = lst_nodes[parent_node.parent_id]
            parent_node = lst_nodes[grandpa_node.parent_id]
        
        parent_id = parent_node.parent_id
        
        # получаем объект предыдущей кнопки
        if parent_id != -1:
            return lst_nodes[lst_nodes[last_buttom].parent_id]
        else:
            return lst_nodes[0]
    
    if message_text == 'Полный список':
        # получаем кнопку, которая была выбрана 
        # на предыдущем шаге
        cur_node = lst_nodes[last_buttom]
        cur_cnt_buttoms_on_keyboard = INF
    else:
        cur_node = find_node_by_text(message_text)
    
    # поиск выбранного класса (кнопки) в графе
    for key in graph.keys():
        if lst_nodes[key].class_name == message_text:
            cur_node = lst_nodes[key]
            break
    
    # если вершина не была найдена в ключах графа, 
    # значит она терминальная, 
    # обрабатываем такие вершины отдельно
    if cur_node == None:
        for _, node in lst_nodes.items():
            if node.class_name == message_text:
                text_class = node.class_name
                # запоминаем, какую кнопку выбрал пользователь
                cur_node = node
                break
    return cur_node


@bot.message_handler(content_types=['text'])
def get_text_messages(message):
    cur_node = None
    cur_cnt_buttoms_on_keyboard = CNT_BUTTOMS_ON_KEYBOARD
    user_id = message.from_user.id

    last_buttom = message_history.get_last_buttom_id(Session, user_id)
    find_node_by_text(message.text, last_buttom)

    cur_node = find_node_by_text()


    #создание новых кнопок
    markup = types.ReplyKeyboardMarkup()

    # запоминаем, какую кнопку выбрал пользователь
    # if message.text == 'Назад':
    #     db.write_message(user_id=user_id, 
    #                 message_id=message.message_id, 
    #                 message_text=cur_node.class_name, 
    #                 last_buttom_id=cur_node.id,
    #                 time=message_datatime(message))
    # else:

    message_history.add(Session, 
                        user_id=user_id, 
                        message_id=message.message_id, 
                        message_text=cur_node.class_name, 
                        last_buttom_id=cur_node.id,
                        time=message_datatime(message))
    
    btn = types.KeyboardButton('Назад')
    markup.add(btn)
    
    if cur_node.node_type == 'END':    
        bot.send_message(message.chat.id, f'Класс вопроса {cur_node.class_name}')

    else:        
        cnt_buttoms = 0
        for buttom_name in cur_node.buttoms:
            btn = types.KeyboardButton(buttom_name)
            markup.add(btn)
            cnt_buttoms += 1
            if cnt_buttoms >= cur_cnt_buttoms_on_keyboard:
                break

        if cur_cnt_buttoms_on_keyboard != INF:
            btn = types.KeyboardButton('Полный список')
            markup.add(btn)
            bot.send_message(message.chat.id, cur_node.text, reply_markup=markup)
        else:
            bot.send_message(message.chat.id, 'Выведен полный список классов', reply_markup=markup)



bot.polling(none_stop=True, interval=0)