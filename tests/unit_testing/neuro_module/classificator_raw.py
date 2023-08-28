import pytest
from torch import nn
import re
import torch
import transformers

# from typing import Any, Union
# from transformers import BertModel
# import numpy as np
# from classificator2 import BertClassifier
# from classificator2 import Classificator, BertClassifier

# #test 1
# clas = Classificator()
# output = clas.predict('мне нужно убрать двор от веток')
# if output==0:
#     print("ok")
# else:
#     print("break")

# # проверка на валидацию данных
# def test_validate_input_string(clas):
#     input_string = "test string"
#     if clas.validate_input(input_string) == input_string:
#         print("ok")
#     else:
#         print("break")
# def test_validate_input_integer(clas):
#     input_integer = 123
#     if clas.validate_input(input_integer) == str(input_integer):
#         print("ok")
#     else:
#         print("break") 
# def test_validate_input_float(clas):
#     input_float = 3.14
#     if clas.validate_input(input_float) == str(input_float):
#        print("ok")
#     else:
#         print("break")
# def test_validate_input_none(clas):
#     input_none = None
#     try:
#         clas.validate_input(input_none)
#     except TypeError as e:
#         if str(e) == "Некорректный формат последовательности. Допустимые форматы: str, int, float.":
#             print("ok")
#         else:
#             print("break")

# def test_validate_input_list(clas):
#     input_list = [1, 2, 3]
#     try:
#         clas.validate_input(input_list)
#     except TypeError as e:
#         if str(e) == "Некорректный формат последовательности. Допустимые форматы: str, int, float.":
#             print("ok")
#         else:
#             print("break")


# test_validate_input_string(clas)
# test_validate_input_integer(clas)
# test_validate_input_float(clas)
# test_validate_input_none(clas)
# test_validate_input_list(clas)


# # тестирование загрузки модели
# def test_load_ai_model_successful(clas):
#     # print('here')
#     # Запустим метод загрузки модели
#     clas.load_ai_model('/home/voronin/chatbot/classifier/bert_model_v1_03052023_8(f1_weighted)')

#     # Проверим, что атрибут ai_model не является None
#     if not clas.ai_model:
#         print("break")
#     else: 
#         print("ok")

# def test_load_ai_model_os_error(clas):


#     # Изменим путь к модели, чтобы вызвать ошибку OSError
    

#     try:
#         # Запустим метод загрузки модели
#         clas.load_ai_model('/hoot/classifier/bert_model_v1_03052023_8(f1_weighted)')
#     except OSError:
#         # Если метод выбросил исключение OSError, то тест пройден
#         print('ok')
#     else:
#         # Если исключение не было выброшено, то тест провален
#         print('break')
    
# # def test_load_ai_model_runtime_error(clas):
# #     try:
# #         # Запустим метод загрузки модели
# #         clas.load_ai_model('/home/voronin/chatbot/classifier/bert_model_v1_03052023_8(f1_weighted)')
# #     except RuntimeError:
# #         # Если метод выбросил исключение RuntimeError, то тест пройден
# #         print("ok")
# #     else:
# #         # Если исключение не было выброшено, то тест провален
# #         print("break")
    
# # test_load_ai_model_successful(clas)
# # test_load_ai_model_os_error(clas)
# # test_load_ai_model_runtime_error(clas)

# import re

# def test_load_regex_model_successfully(clas):
#     clas.load_regex_model()
#     if len(clas.regex_model) == 4 and all(isinstance(regex, type(re.compile(''))) for regex in clas.regex_model):
#         print("ok")
#     else:
#         print("break")

# def test_load_regex_model_raises_os_error(clas):
#     try:
#         with open('/home/voronin/chatier/regex_model.txt', 'r') as f:
#             clas.regex_model = [re.compile(line.strip()) for line in f.readlines()]
#     except OSError:
#         print("ok")
#     else:
#         print("break")

# test_load_regex_model_successfully(clas)
# test_load_regex_model_raises_os_error(clas)

# def test_load_tokenizer(clas):
# # случай, когда токенизатор загружается успешно
    
#     clas.load_tokenizer()
#     if clas.tokenizer is not None:
#         print("ok")
#     else:
#         print("break")

# test_load_tokenizer(clas)

# def test_preprocess_input(clas):
#     input_str = "This is a sample input string for testing the preprocess_input function."
#     expected_output_shape = (1, 512)
#     expected_output_dtype = torch.int64

#     # Test if output tensor has correct shape and dtype
#     output_tensor = clas.preprocess_input(input_str)
#     if output_tensor.shape == expected_output_shape and output_tensor.dtype == expected_output_dtype:
#         print("ok")
#     else:
#         print("break")

#     # Test if output tensor contains non-zero elements
#     if (output_tensor != 0).any():
#         print("ok")
#     else:
#         print("break")


# # test_preprocess_input(clas)

# def test_predict(clas):
# # Проверка классификации для строк
#     if clas.predict("люстра не горит") == 8:
#         print("ok")
#     else:
#         print("break")


#     if clas.predict("крышу сделали") == 11:
#         print("ok")
#     else:
#         print("break")

#     # Проверка классификации для чисел
#     if clas.predict(1234) == 7:
#         print("ok")
#     else:
#         print("break")

#     if clas.predict(12.34) == 7:
#         print("ok")
#     else:
#         print("break")

#     # Проверка на некорректный формат последовательности
#     try:
#         _ = clas.predict(None)
#         print("break")
#     except TypeError:
#         print("ok")

#     try:
#         pr = clas.predict('')
#         print("ok")
#     except TypeError:
#         print("break")
# test_predict(clas)