from typing import Any, Union

class Classificator:
    def __init__(self) -> None:
        self.load_ai_model()
        self.load_regex_model()

        ...

    def load_ai_model(self) -> None:
        """Загрузка ИИ-модели классификации на GPU.

        Raises:
            OSError: Ошибка при загрузке файлов модели из файлового хранилища.

            RuntimeError: Ошибка при загрузке модели на GPU
        """
        
        ...

    def load_regex_model(self) -> None:
        """Загрузка rule-based модели классификации.

        Raises:
            OSError: Ошибка при загрузке файлов модели из файлового хранилища 
        """

        ...

    def validate_input(self, input: Any) -> str:
        """Валидация входной последовательности для классификации.

        Допустимые форматы: str, int, float.
        Args:
            input (Any): Входная последовательность

        Raises:
            TypeError: Некорректный формат последовательности

        Returns:
            str: Входная последовательность в виде строки
        """

        ...

    def predict(self, input: Union[str, int, float]) -> int:
        """Классификация входной последовательности (соотнесение к классу).

        Args:
            input (Union[str, int, float]): Входная последовательность

        Raises:
            TypeError: Некорректный формат последовательности

            RuntimeError: Ошибка при работе моделей классификации

        Returns:
            int: Предсказанный класс последовательности
        """
        
        ...
