from pathlib import Path
from decouple import Config, RepositoryEnv
import pika
from pika.exchange_type import ExchangeType
from pika.exceptions import (
    AMQPConnectionError,
    ConnectionClosed, 
    UnroutableError,
    StreamLostError,
    ChannelWrongStateError,
    ConnectionWrongStateError,
    ChannelClosed
)
import ssl
from pathlib import Path
import time


class RabbitMQ:
    """Класс, предоставляющий интерфейс взаимодействия с RabbitMQ."""

    def __init__(self) -> None:
        """Функция инициализации класса и загрузки 
        конфигурационного файла для взаимодействия с RabbitMQ."""
        
        # Настройка конфигурационного файла
        DOTENV_FILE = str(Path(*Path(__file__).resolve().parent.parts, '.env'))
        self.config = Config(RepositoryEnv(DOTENV_FILE))

        #
        self.TLS_DIR = str(Path(*Path(__file__).resolve().parent.parts, self.config("TLS_DIR")))
        
        # 
        self.NN_REQUEST_Q_NAME = self.config("RMQ_NNDRIVER_Q")
        self.NN_REQUEST_K_NAME = self.config("RMQ_NNDRIVER_K")

        self.RK_REQUEST_Q_NAME = self.config("RMQ_RKDRIVER_Q")
        self.RK_REQUEST_K_NAME = self.config("RMQ_RKDRIVER_K")

        self.REQUEST_E_NAME = self.config("RMQ_DRIVERS_E")

        #
        self.RESPONSE_Q_NAME = self.config("RMQ_CONTROLLER_Q")
        self.RESPONSE_E_NAME = self.config("RMQ_CONTROLLER_E")
        self.RESPONSE_K_NAME = self.config("RMQ_CONTROLLER_K")

        #
        self.timeout = 3
        self.hb_timeout = 600
        self.bc_timeout = 300

    def get_rabbitmq_connection_params(self) -> pika.ConnectionParameters:
        """Функция, возвращающая параметры подключения к RabbitMQ.

        Returns:
            pika.ConnectionParameters: Сформированный набор параметров.
        """
        credentials = pika.PlainCredentials(self.config("RMQ_USER"), self.config("RMQ_PWD"))
        is_secure = bool(int(self.config("TLS_SECURE")))

        if is_secure:
            context = ssl.create_default_context(cafile=self.TLS_DIR + "/ca_certificate.pem")
            context.verify_mode = ssl.CERT_REQUIRED
            context.load_cert_chain(self.TLS_DIR + "/client_chatbot_certificate.pem", 
                                    self.TLS_DIR + "/client_chatbot_key.pem")
            
            ssl_options = pika.SSLOptions(context, self.config("TLS_CN"))
            
            return pika.ConnectionParameters(
                heartbeat=self.hb_timeout,
                blocked_connection_timeout=self.bc_timeout,
                port=self.config("RMQ_TLS_PORT"),
                host=self.config("RMQ_HOST"),
                ssl_options=ssl_options,
                virtual_host=self.config("RMQ_VHOST"),
                credentials=credentials)
        else:
            return pika.ConnectionParameters(
                heartbeat=self.hb_timeout,
                blocked_connection_timeout=self.bc_timeout,
                port=self.config("RMQ_TCP_PORT"),
                host=self.config("RMQ_HOST"),
                virtual_host=self.config("RMQ_VHOST"),
                credentials=credentials)


    def prepare_rabbitmq_structure(self) -> tuple[int, str]:
        """Инициализация структуры очередей в RabbitMQ, 
        с которыми будем происходить взаимодействие. Если очереди уже существует, 
        то их повторная инициализация будет проигнорирована. 

        Returns:
            tuple[int, str]: Кортеж из статуса выполнения операции и 
            текстового сообщения с описанием возникшей ошибки.
        """
        ret_status, msg = 0, ""

        try:
            self.channel.exchange_declare(exchange=self.REQUEST_E_NAME, 
                                          exchange_type=ExchangeType.direct,
                                          durable=True)

            # Объявление ветки для передачи 
            # запросов на исполнение нейросетевым модулем
            self.tasks_queue = self.channel.queue_declare(self.NN_REQUEST_Q_NAME, durable=True)
            self.channel.queue_bind(exchange=self.REQUEST_E_NAME, 
                                    queue=self.tasks_queue.method.queue, 
                                    routing_key=self.NN_REQUEST_K_NAME)
            
            # Объявление ветки для передачи 
            # запросов на исполнение
            # модулем взаимодействия с Роскварталом
            self.tasks_queue = self.channel.queue_declare(self.RK_REQUEST_Q_NAME, durable=True)
            self.channel.queue_bind(exchange=self.REQUEST_E_NAME, 
                                    queue=self.tasks_queue.method.queue, 
                                    routing_key=self.RK_REQUEST_K_NAME)
            
            # Объявление ветки для получения 
            # результатов исполнения запросов
            self.channel.exchange_declare(exchange=self.RESPONSE_E_NAME, 
                                          exchange_type=ExchangeType.direct,
                                          durable=True)
            self.results_queue = self.channel.queue_declare(self.RESPONSE_Q_NAME, 
                                                            durable=True)
            self.channel.queue_bind(exchange=self.RESPONSE_E_NAME, 
                                    queue=self.results_queue.method.queue, 
                                    routing_key=self.RESPONSE_K_NAME)
            
            # 
            self.channel.basic_qos(prefetch_count=1)
        except (AMQPConnectionError, ConnectionClosed, StreamLostError) as e:
            ret_status, msg = -1, str(e)
        
        return (ret_status, msg)

    def connect(self) -> tuple[int, str]:
        """Функция для установления соединения с RabbitMQ.

        Returns:
            tuple[int, str]: Кортеж из статуса выполнения операции и 
            текстового сообщения с описанием возникшей ошибки.
        """

        ret_status, msg = 0, ""
        
        #
        try:
            self.connection = pika.BlockingConnection(self.get_rabbitmq_connection_params())
            self.channel = self.connection.channel()
        # Проблемы с подключением к RabbitMQ
        except (AMQPConnectionError, ConnectionClosed, StreamLostError) as e:
            ret_status, msg = -1, str(e)

        return (ret_status, msg)
    
    def acknowledge(self, method: pika.spec.Basic.Deliver, 
                    name: str, params: dict={}) -> tuple[int, str]:
        """Отправка уведомления name (c параметрами params в канал channel) 
        со статусами исполнения полученных запросов из очереди.

        Args:
            name (str): Категория уведомления.
            params (dict): Параметры уведомления.
            channel (pika.adapters.blocking_connection.BlockingChannel): Открытый канал.
            method (pika.spec.Basic.Deliver): Мета-информация запроса, для которого отправляется уведомление.

        Returns:
            tuple[int, str]: Кортеж из статуса выполнения операции и 
            текстового сообщения с описанием возникшей ошибки.
        """
        
        #
        ret_status, msg = 0, ""
        ack_type = {
            'ack': self.channel.basic_ack,
            'nack': self.channel.basic_nack,
            'reject': self.channel.basic_reject
        }
        
        #
        try:
            ack_type[name](delivery_tag=method.delivery_tag, **params)    
        except (KeyError, AMQPConnectionError, 
                ConnectionClosed, StreamLostError) as e:
            ret_status, msg = -1, str(e)
            
        return (ret_status, msg)
    
    def publish_data(self, exchange_name, r_key, data: str) -> tuple[int, str]:
        """Функция добавления data в очередь по указанному пути.

        Args:
            data (str): Cериализованные данные.
            exchange_name (str): ... . 
            r_key (str): ... .


        Returns:
            tuple[int, str]: Кортеж из статуса выполнения операции и 
            текстового сообщения с описанием возникшей ошибки.
        """
        
        ret_status, msg = 0, ""

        #
        try:
            self.channel.basic_publish(exchange=exchange_name,
                                       routing_key=r_key,
                                       properties=pika.BasicProperties(
                                           delivery_mode=pika.spec.PERSISTENT_DELIVERY_MODE),
                                       body=data)
        except (ChannelWrongStateError, ConnectionClosed, AMQPConnectionError,
                UnroutableError, StreamLostError, ConnectionWrongStateError,
                ChannelClosed) as e:
            ret_status, msg = -1, str(e)
        
        return (ret_status, msg)
    
    def set_consume_queue(self, queue_name: str, callback_func) -> tuple[int, str]:
        """Функция для задания очереди, из которой будут извлекаться новые запросы.

        Args:
            queue_name (str): Название очереди, которая будет прослушиваться.
            callback_func (func): Функция-обработчик.

        Returns:
            tuple[int, str]: Кортеж из статуса выполнения операции и 
            текстового сообщения с описанием возникшей ошибки.
        """
        
        ret_status, msg = 0, ""
        
        #
        try:
            self.channel.basic_consume(queue=queue_name, 
                                   on_message_callback=callback_func, auto_ack=False)
        except (AMQPConnectionError, ConnectionClosed, 
                UnroutableError, StreamLostError) as e:
            ret_status, msg = -1, str(e)
            
        return (ret_status, msg)
    
    def call_timeout(self, secnds=None) -> None:
        """Функция для установки задержки.

        Args:
            secnds (int, optional): Длительность задержки в секундах. Если указано значение None,
            то будет использовано значение по умолчанию.
        """
        
        wait_time = secnds if secnds else self.timeout
        print(f'Таймаут до следующей обработки: {wait_time} секунд')
        time.sleep(wait_time)


    def try_to_establish_rabbitmq_connect(self, consume_queue=None, callback=None):
        """Функция для предпринятия множественных попыток 
        установления соединения с сервисом RabbitMQ."""
        
        print("Установка соединения с Кроликом")

        ret_value = -1
        while ret_value < 0:
            # Установление соединения с RabbitMQ
            ret_value, msg = self.connect()
            if ret_value < 0:
                print(msg)
                self.call_timeout()
                continue

            # Повторная инициализация используемых стрктур данных в RabbitMQ
            ret_value, msg = self.prepare_rabbitmq_structure()
            if ret_value < 0:
                print(msg)
                self.call_timeout()
                continue
            
            # Задание RabbitMQ-очереди для прослушивание на наличие новых запросов
            if consume_queue is not None:
                ret_value, msg = self.set_consume_queue(consume_queue, callback)
                if ret_value < 0:
                    print(msg)
                    self.call_timeout()
                    continue

        print("Успешное соединение с Кроликом")

    def disconnect(self) -> tuple[int, str]:
        """Функция для закрытия соединения с RabbitMQ.

        Returns:
            tuple[int, str]: Кортеж из статуса выполнения операции и 
            текстового сообщения с описанием возникшей ошибки.
        """

        ret_status, msg = 0, ""

        try:
            #
            self.channel.close()
            #
            self.connection.close()
        except (AMQPConnectionError, ConnectionClosed, 
                StreamLostError, ChannelWrongStateError) as e:
            ret_status, msg = -1, str(e)
            
        return (ret_status, msg)
