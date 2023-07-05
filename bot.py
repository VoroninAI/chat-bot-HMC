import telebot
from telebot import types
from make_graph import make_graph
import sys
sys.path.insert(0, 'C:\\Users\\Professional\\Documents\\code\\chatbot\\db')
from db.db_connect import DB


bot = telebot.TeleBot('5803330055:AAFuXwyJZOaMIzGdbuR8GEgNtNeyDeFtAkY')
graph, lst_nodes = make_graph('configs/classifier_old.json')
INF = 1000


@bot.message_handler(commands=['start'])
def start(message):
    # запоминаем, что последняя кнопка, 
    # нажатая пользователем - "start"
    db_user_info = DB()
    db_user_info.write_row(user_id=message.from_user.id, last_buttom=0)
    markup = types.ReplyKeyboardMarkup()
    start_node_id = 0
    cnt_buttoms_on_keyboard = 3
    cnt_buttoms = 0
    
    # вывод первого уровня классов
    for cur_node_id in graph[start_node_id]:
        buttom_text = lst_nodes[cur_node_id].class_name
        btn = types.KeyboardButton(buttom_text)
        markup.add(btn)
        cnt_buttoms += 1
        if cnt_buttoms >= cnt_buttoms_on_keyboard:
            break
    
    btn = types.KeyboardButton('Полный список')
    markup.add(btn)
    # вывод приветственного сообщения
    bot.send_message(message.from_user.id, lst_nodes[start_node_id].text, reply_markup=markup)


@bot.message_handler(content_types=['text'])
def get_text_messages(message):
    cur_node = None
    user_id = message.from_user.id
    db_user_info = DB()
    last_class = db_user_info.get_last_buttom_id(user_id)
    cnt_buttoms_on_keyboard = 3

    # обработка кнопки "назад"
    if message.text == 'Назад':
        # получаем id предыдущей кнопки
        parent_id = lst_nodes[last_class].parent_id

        # получаем объект предыдущей кнопки
        if  parent_id != -1:
            cur_node = lst_nodes[lst_nodes[last_class].parent_id]
        else:
            cur_node = lst_nodes[0]
    
    elif message.text == 'Полный список':
        # получаем кнопку, которая была выбрана 
        # на предыдущем шаге
        cur_node = lst_nodes[last_class]
        cnt_buttoms_on_keyboard = INF
    else:
        # поиск выбранного класса (кнопки) в графе
        for key in graph.keys():
            if lst_nodes[key].class_name == message.text:
                cur_node = lst_nodes[key]
                break

    #создание новых кнопок
    markup = types.ReplyKeyboardMarkup()
    
    # если вершина не была найдена в ключах графа, 
    # значит она терминальная, 
    # обрабатываем такие вершины отдельно
    if cur_node == None:
        for _, node in lst_nodes.items():
            if node.class_name == message.text:
                text_class = node.class_name
                # запоминаем, какую кнопку выбрал пользователь
                db_user_info.update_last_buttom(user_id, node.id)
                break
        btn = types.KeyboardButton('Назад')
        markup.add(btn)
        
        if cnt_buttoms_on_keyboard != INF:
            btn = types.KeyboardButton('Полный список')
            markup.add(btn)
            bot.send_message(message.chat.id, f'Класс вопроса {text_class}')
        else:
            bot.send_message(message.chat.id, 'Выведен полный список классов', reply_markup=markup)

    else:
        # запоминаем, какую кнопку выбрал пользователь
        db_user_info.update_last_buttom(user_id, cur_node.id)
        
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        cnt_buttoms = 0
        for buttom_name in cur_node.buttoms:
            btn = types.KeyboardButton(buttom_name)
            # last_class = cur_node.id
            markup.add(btn)
            cnt_buttoms += 1
            if cnt_buttoms >= cnt_buttoms_on_keyboard:
                break

        btn = types.KeyboardButton('Назад')
        markup.add(btn)

        if cnt_buttoms_on_keyboard != INF:
            btn = types.KeyboardButton('Полный список')
            markup.add(btn)
            bot.send_message(message.chat.id, cur_node.text, reply_markup=markup)
        else:
            bot.send_message(message.chat.id, 'Выведен полный список классов', reply_markup=markup)


bot.polling(none_stop=True, interval=0)