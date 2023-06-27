import telebot
from telebot import types
import json
import copy

bot = telebot.TeleBot('5803330055:AAFuXwyJZOaMIzGdbuR8GEgNtNeyDeFtAkY')


# Функция, обрабатывающая команду /start храним информацию о пользователе
@bot.message_handler(commands=['start'])
def start(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)

    for name, _ in sheme['main_classes']['buttoms']:
        btn = types.KeyboardButton(name)
        markup.add(btn)
    
    bot.send_message(message.from_user.id, BOT_DESCRIPTION, reply_markup=markup)


# Получение сообщений от пользователя
@bot.message_handler(content_types=["text"])
def handle_text(message):

    was_classified = False
    print(2)
    for name, _ in DCT:
        if name == message.text:
            DCT = DCT[name]
            was_classified = True
            break

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    for name, _ in DCT:
        btn = types.KeyboardButton(name)
        markup.add(btn)
    
    bot.send_message(message.from_user.id, DCT['text'], reply_markup=markup)

    if was_classified:
        bot.send_message(message.chat.id, 'Здесь будет происходить классификация текста')


# @bot.message_handler(content_types=['text'])
# def get_text_messages(message):

#     if message.text == '👋 Поздороваться':
#         markup = types.ReplyKeyboardMarkup(resize_keyboard=True) #создание новых кнопок
#         btn1 = types.KeyboardButton('Как стать автором на Хабре?')
#         btn2 = types.KeyboardButton('Правила сайта')
#         btn3 = types.KeyboardButton('Советы по оформлению публикации')
#         markup.add(btn1, btn2, btn3)
#         bot.send_message(message.from_user.id, '❓ Задайте интересующий вас вопрос', reply_markup=markup) #ответ бота


#     elif message.text == 'Как стать автором на Хабре?':
#         bot.send_message(message.from_user.id, 'Вы пишете первый пост, его проверяют модераторы, и, если всё хорошо, отправляют в основную ленту Хабра, где он набирает просмотры, комментарии и рейтинг. В дальнейшем премодерация уже не понадобится. Если с постом что-то не так, вас попросят его доработать.\n \nПолный текст можно прочитать по ' + '[ссылке](https://habr.com/ru/sandbox/start/)', parse_mode='Markdown')

#     elif message.text == 'Правила сайта':
#         bot.send_message(message.from_user.id, 'Прочитать правила сайта вы можете по ' + '[ссылке](https://habr.com/ru/docs/help/rules/)', parse_mode='Markdown')

#     elif message.text == 'Советы по оформлению публикации':
#         bot.send_message(message.from_user.id, 'Подробно про советы по оформлению публикаций прочитать по ' + '[ссылке](https://habr.com/ru/docs/companies/design/)', parse_mode='Markdown')


#обязательная для работы бота часть
bot.polling(none_stop=True, interval=0) 