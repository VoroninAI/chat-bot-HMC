import telebot
from telebot import types
from make_graph import make_graph

bot = telebot.TeleBot('5803330055:AAFuXwyJZOaMIzGdbuR8GEgNtNeyDeFtAkY')
graph, lst_nodes = make_graph('configs/classifier_old.json')

last_class = 0


@bot.message_handler(commands=['start'])
def start(message):
    markup = types.ReplyKeyboardMarkup()

    start_node_id = 0
    
    # вывод первого уровня классов
    for cur_node_id in graph[start_node_id]:
        buttom_text = lst_nodes[cur_node_id].class_name
        btn = types.KeyboardButton(buttom_text)
        markup.add(btn)
    
    # вывод приветственного сообщения
    bot.send_message(message.from_user.id, lst_nodes[start_node_id].text, reply_markup=markup)


@bot.message_handler(content_types=['text'])
def get_text_messages(message):
    cur_node = None
    global last_class

    # обработка кнопки назад
    if message.text == 'Назад':
        # получаем id предыдущей кнопки
        parent_id = lst_nodes[last_class].parent_id

        if  parent_id != -1:
            cur_node = lst_nodes[lst_nodes[last_class].parent_id]
        else:
            cur_node = lst_nodes[0]
    else:
        # поиск выбранного класса в графе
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
                break
        btn = types.KeyboardButton('Назад')
        markup.add(btn)
        bot.send_message(message.chat.id, f'Класс вопроса {text_class}')

    else:
        # 
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        for buttom_name in cur_node.buttoms:
            btn = types.KeyboardButton(buttom_name)
            last_class = cur_node.id
            markup.add(btn)
        
        btn = types.KeyboardButton('Назад')
        markup.add(btn)
        bot.send_message(message.chat.id, cur_node.text, reply_markup=markup)


bot.polling(none_stop=True, interval=0)