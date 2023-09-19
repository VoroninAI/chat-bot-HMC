import logging

class LoggingHandler:
    def __init__(self, level = logging.INFO, stdout = True):
        """Инициализация логирования нейросетевого.

        Args:
            level (int, optional): Уровень логирования. Используются уровни из
            библиотеки logging. Defaults to logging.INFO.

            stdout (bool, optional): Логировать ли в STDOUT. Defaults to False
            (логирование в файл .log).

        Формат логов - %(`asctime`)s - [%(`levelname`)s] - (%(`filename`)s).
        %(`funcName`)s(%(`lineno`)d) - %(`message`)s, где:
        
        1. `asctime` - дата и время ошибки (системное)
        2. `levelname` - уровень ошибки (`INFO`, `WARNING`, `ERROR`, `FATAL`)
        3. `filename` - имя .py файла, в котором вызван лог
        4. `funcName` - имя функции, в котором вызван лог
        5. `lineno` - номер строки, в которой вызван лог
        6. `message` - сообщение лога
        """
        self.log = logging.getLogger(self.__class__.__name__)
        self.log.setLevel(level)

        self.__log_format = f"%(asctime)s - [%(levelname)s] - (%(filename)s).%(funcName)s(%(lineno)d) - %(message)s"

        if stdout:
            handler = logging.StreamHandler()
        else:
            handler = logging.FileHandler(filename='.log', encoding='utf-8', mode='a')
        
        handler.setLevel(level)
        handler.setFormatter(logging.Formatter(self.__log_format))

        self.log.addHandler(handler)
