from rabbitmq import RabbitMQ
from threading import Thread
from tg_handler import TelegramHandler, rmq_request_callback
from controller import Controller

####################
#### BOT STARTUP ###
####################

# Обработчик действий пользователя
# в tg-чате с ботом
TG_HANDLER = TelegramHandler()

# Инициализация модуля управления
CONTROLLER = Controller()

# Соединение для отправки данных в rabbitmq-очереди
RMQ_SENDER = RabbitMQ()
RMQ_SENDER.try_to_establish_rabbitmq_connect()

# Соединение для получения данных из rabbitmq-очередей
RMQ_RECIEVER = RabbitMQ()
RMQ_RECIEVER.try_to_establish_rabbitmq_connect(RMQ_RECIEVER.RESPONSE_Q_NAME, 
                                             rmq_request_callback)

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