from pathlib import Path
from decouple import Config, RepositoryEnv
import pika
from pika.exchange_type import ExchangeType
from pika.exceptions import AMQPConnectionError, ConnectionClosed, UnroutableError, StreamLostError

class RabbitMQ:
    """Класс, предоставляющий интерфейс взаимодействия с RabbitMQ."""

    def __init__(self) -> None:
        """Функция инициализации класса и загрузки конфигурационного файла для взаимодействия с RabbitMQ."""
        
        # Настройка конфигурационного файла
        DOTENV_FILE = str(Path(*Path(__file__).resolve().parent.parts, '.env'))
        self.config = Config(RepositoryEnv(DOTENV_FILE))

    def get_rabbitmq_connection_params(self) -> pika.ConnectionParameters:
        """Функция, возвращающая параметры подключения к RabbitMQ.

        Returns:
            pika.ConnectionParameters: Сформированный набор параметров.
        """
        credentials = pika.PlainCredentials(self.config("RMQ_USER"), self.config("RMQ_PWD"))
 
        return pika.ConnectionParameters(
            port=self.config("RMQ_PORT"),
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
            # Объявление ветки для передачи запросов в нейросетевой модуль на исполнение 
            # TODO: queue params
            self.channel.exchange_declare()
            self.tasks_queue = self.channel.queue_declare()
            self.channel.queue_bind()
            
            # Объявление ветки для передачи результатов исполнения запросов контроллеру
            # TODO: queue params
            self.channel.exchange_declare()
            self.results_queue = self.channel.queue_declare()
            self.channel.queue_bind()
            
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
    
    def insert_request(self, data: str) -> tuple[int, str]:
        """Функция добавления data в очередь с результатами исполнения запросов.

        Args:
            data (str): Cериализованные данные.

        Returns:
            tuple[int, str]: Кортеж из статуса выполнения операции и 
            текстового сообщения с описанием возникшей ошибки.
        """
        
        ret_status, msg = 0, ""

        #
        try:
            self.channel.basic_publish(exchange=self.config('RABBITMQ_RESULTS_EXCHANGE'),
                                       routing_key=self.config('RABBITMQ_RESULTS_RKEY'),
                                       properties=pika.BasicProperties(
                                           delivery_mode=pika.spec.PERSISTENT_DELIVERY_MODE),
                                       body=data)
        except (AMQPConnectionError, ConnectionClosed, 
                UnroutableError, StreamLostError) as e:
            ret_status, msg = -1, str(e)
        
        return (ret_status, msg)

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
        except (AMQPConnectionError, ConnectionClosed, StreamLostError) as e:
            ret_status, msg = -1, str(e)
            
        return (ret_status, msg)
