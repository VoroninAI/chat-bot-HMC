import re
import os
from deeppavlov import train_model, build_model
from deeppavlov.core.commands.utils import parse_config
from config import settings
"""показания счетчика передать - вода 15 кубов свет 452
счетчики передать - 18 вода
передать показания счетчика воды - 491
воду примите - 127
"""
from dataclasses import dataclass, field

class Entities:
    skips: tuple = ('O')
    continues: tuple = ('I', 'I-PER')

    data: dict = {
        'apartment': [],
        'building': [],
        'street': [],
        'entrance': [],
        'phone_number': [],
        'floor': [],
        'fullname': [],
        'keywords': [],
        'water': [],
        'ox': [],
        'electricity': []
    }

    correspondance: dict = {
        'B-APT': 'apartment',
        'B-PER': 'fullname',
        'B-W': 'keywords',
        'B-HSE': 'building',
        'B-STR': 'street',
        'B-ENT': 'entrance',
        'B-TEL': 'phone_number',
        'B-LVL': 'floor'
    }
    
    def __repr__(self) -> str:
        return str(self.data)

    @classmethod
    def from_ner(cls, ner: dict) -> 'Entities':
        output = cls()

    
        for key in ner:  # Итерация по ключам словаря
            # values = ner[key]
            output.data[Entities.correspondance[key]] = ner[key]
            # for value in values:  # Итерация по значениям для каждого ключа
                
            

        # current_tag = None
        # for token in ner.keys():
        #     # skip "O" tag
        #     if ner[token] not in Entities.skips:
        #         # process "I*" tags
        #         if ner[token] in Entities.continues:
        #             attr_name = Entities.correspondance[current_tag]
        #             output.data[attr_name] += ' '
        #             output.data[attr_name] += token
        #         # process start tags
        #         else:
        #             attr_name = Entities.correspondance[ner[token]]
        #             current_tag = ner[token]
        #             if len(output.data[attr_name]) == 0:
        #                 output.data[attr_name] += token
        #             else:
        #                 output.data[attr_name] += ' '
        #                 output.data[attr_name] += token

        return output        

    def add_regex_number(self, number: dict) -> None:
        # update if only regex found something
        # if len(number) != 0:
        self.data['phone_number'] = number['B-TEL']

    def add_regex_c_readings(self, c_readings: dict) -> None:
        self.data['water'] = c_readings['вода']
        self.data['electricity'] = c_readings['свет']
        self.data['ox'] = c_readings['газ']

class Validator:
    
    def __init__(self):
        # self.phone_number_regex = re.compile(r'(\+7|8)\s*\d{3}\s*\d{3}\s*\d{2}\s*\d{2}')
        # self.phone_number_regex = re.compile(r'(?:\+7|8)[\s-]?\(?(\d{3})\)?[\s-]?(\d{3})[\s-]?(\d{2})[\s-]?(\d{2})')
        self.phone_number_regex = re.compile(r'(?:\+7|8)[\s-]?\(?\d{3}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}')
        # self.counter_reading_regex = re.compile(r'\d{5,10}')
        self.counter_reading_regex = re.compile(r'(?:показания|пок)?\s*[.:-]?\s*\d{2,7}', re.IGNORECASE)
        self.counter_reading_regex_water = re.compile(r'(\d{2,5}).*вод[уаеы]|\bвод[уаеы]\b.*?(\d{2,5})', re.IGNORECASE)
        self.counter_reading_regex_lite = re.compile(r'(\d{2,7}).*свет[ау]?|\bсвет[ау]?\b.*?(\d{2,7})', re.IGNORECASE)
        self.counter_reading_regex_ox = re.compile(r'(\d{2,7}).*газ[ау]?|\bгаз[ау]?\b.*?(\d{2,7})', re.IGNORECASE)
        #self.counter_reading_regex = re.compile(r'показания\D*(\d{5,10})')
        self.model_config = parse_config(settings.NER_BASE)

        # self.model_config['chainer']['pipe'][2]['load_path'] = '/home/voronin/chatbot/ner/dp'
        self.model_config['chainer']['pipe'][1]['load_path'] = settings.NN_DIR + settings.NER_DICT
        self.model_config['chainer']['pipe'][1]['save_path'] = settings.NN_DIR + settings.NER_DICT
        self.model_config['chainer']['pipe'][2]['load_path'] = settings.NN_DIR + settings.NER_MODEL
        self.model_config['chainer']['pipe'][2]['save_path'] = settings.NN_DIR + settings.NER_MODEL
        self.ner_model = build_model(self.model_config)
        

    def extract_all_entities(self, text: str) -> dict:
        # extract and save entities with ner model
        bio_entities = self.extract_bio_entities(text)
        output = Entities.from_ner(bio_entities)
        
        # extract and save phone with regex
        phone_number = self.extract_phone_number(text)
        output.add_regex_number(phone_number)

        # extract and save counter readings with regex
        c_readings = self.extract_counter_readings(text)
        output.add_regex_c_readings(c_readings)

        return output
        
    def extract_phone_number(self, text):
        """Извлекает номер телефона из текста.
            Возвращает найденный номер / номера в виде строки 
        """
        dictionary = {}
        phone_number = None
 
        matches = self.phone_number_regex.findall(text)
        dictionary = {'B-TEL': matches if matches else []}

        return dictionary
    
    def split_string(self, input_string):
        words = input_string.split()  # Разделение строки на слова
        substrings = []  # Список подстрок
        current_substring = ''  # Текущая подстрока

        for word in words:
            if len(input_string) > 512:
                raise ValueError("Длина строки превышает 512 символов")
            if len(current_substring) + len(word) + 1 <= 512:  # Проверка, не превышает ли длина текущей подстроки 512 символов после добавления нового слова
                if current_substring:  # Если текущая подстрока не пуста
                    current_substring += ' ' + word  # Добавляем пробел и новое слово
                else:
                    current_substring = word  # Иначе просто добавляем новое слово
            else:
                substrings.append(current_substring)  # Сохраняем текущую подстроку в список
                current_substring = word  # Начинаем новую подстроку с нового слова
        
        if current_substring:  # Добавляем последнюю оставшуюся подстроку, если она не пустая
            substrings.append(current_substring)

        return substrings
    
    def extract_bio_entities(self, text):
        """Извлекает из текста все найденные с помощью NER модели сущности.
        Возвращает найденные сущности в виде словаря {'текст':"метка"}

        """
        dictionary = {}
       
        last_tag = ''
        texts = self.split_string(text)
        for line in texts:
            bio_entities = self.ner_model([line]) # метод для извлечения сущностей с помощью NER модели
            tokens = bio_entities[0][0] # текст
            labels = bio_entities[1][0] # метки
            for token, label in zip(tokens, labels):
                

                if label == 'O':
                    continue

                if label in ['B-PER', 'I-PER']:
                    dictionary.setdefault('B-PER', []).append(token)
                    continue
                if label not in ['O', 'I']:
                    dictionary.setdefault(label, []).append(token)
                    # dictionary[label].append(token)
                    last_tag = label
                
                if label == 'I' and last_tag != '':
                    dictionary.setdefault(last_tag, []).append(token)

        # Удаление телефона, найденного с помощью модели (плохо обучена на телефонах) вместо нее это сделают регулярки
        if 'B-TEL' in dictionary:
            del dictionary['B-TEL']

        for string in dictionary['B-APT']:
            if string.isdigit():
                dictionary['B-APT'] = string
                break
        
        for string in dictionary['B-HSE']:
            if string.isdigit():
                dictionary['B-HSE'] = string
                break
        
        for string in dictionary['B-LVL']:
            if string.isdigit():
                dictionary['B-LVL'] = string
                break
        
        for string in dictionary['B-ENT']:
            if string.isdigit():
                dictionary['B-ENT'] = string
                break

        return dictionary
    
    def extract_counter_readings(self, text):
        """Извлекает показания счетчиков из текста.
        Возвращает набор цифр - показания
        """
        water_match = self.counter_reading_regex_water.search(text)
        lite_match = self.counter_reading_regex_lite.search(text)
        ox_match = self.counter_reading_regex_ox.search(text)
        dictionary = {}
        dictionary['вода'] = None
        dictionary['свет'] = None
        dictionary['газ'] = None
        if ox_match:
            # Подстрока счетчика воды найдена
            ox_reading = ox_match.group()  # Получить полное совпадение
            ox_digits = ox_match.groups()  # Получить группы с цифрами
            dictionary['газ'] = ox_digits[0] if ox_digits[0] is not None else ox_digits[1]
            # print("Найдена подстрока счетчика воды:", ox_match)
            # print("Цифры в подстроке:", ox_match)

        if water_match:
            # Подстрока счетчика воды найдена
            water_reading = water_match.group()  # Получить полное совпадение
            water_digits = water_match.groups()  # Получить группы с цифрами
            dictionary['вода'] = water_digits[0] if water_digits[0] is not None else water_digits[1]
            # print("Найдена подстрока счетчика воды:", water_reading)
            # print("Цифры в подстроке:", water_digits)
            

        if lite_match:
            lite_reading = lite_match.group()  # Получить полное совпадение
            lite_digits = lite_match.groups()  # Получить группы с цифрами
            dictionary['свет'] = lite_digits[0] if lite_digits[0] is not None else lite_digits[1]

        return dictionary