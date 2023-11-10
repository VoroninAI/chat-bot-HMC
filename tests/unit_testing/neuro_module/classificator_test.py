import pytest
from data.classificator_data import empty_str, correct_str

class TestClassificator:
    # int входная последовательность
    def test_int_input(clf):
        ...

    # float входная последовательность
    def test_float_input(clf):
        ...

    # list/tuple/set/другое входная последовательность
    def test_non_convertable_input(clf):
        ...

    # пустая строка входная последовательность
    def test_empty_str_input(clf):
        ...

    # обычная строка входная последовательность
    def test_correct_str_input(clf):
        ...

    # какие-нибудь дополнительные тесты про проверку gpu или еще что-нибудь
    def test_model_behaivour(clf):
        ...