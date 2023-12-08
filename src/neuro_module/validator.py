import re
import os
from deeppavlov import train_model, build_model
from deeppavlov.core.commands.utils import parse_config
from pathlib import Path
from typing import Any, Union
from dataclasses import dataclass, field
from pymorphy2 import MorphAnalyzer

"""показания счетчика передать - вода 15 кубов свет 452
счетчики передать - 18 вода
передать показания счетчика воды - 491
воду примите - 127
"""


class Entities:
    skips: tuple = ('O')
    continues: tuple = ('I', 'I-PER')

    data: dict = {
        'apartment': '',
        'building': '',
        'street': '',
        'entrance': '',
        'phone_number': '',
        'floor': '',
        'fullname': '',
        'first_name': '',
        'last_name': '',
        'middle_name': '',
        'keywords': '',
        'hot_water': '',
        'cold_water': '',
        'electricity': ''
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
            if key == 'B-PER':
                split_name = parse_fio(' '.join(ner['B-PER']))
                blob = {}

                if  'first_name' in split_name and split_name['first_name'] != '' :
                    output.data['first_name'] = split_name['first_name'].normal_form
                if 'last_name' in split_name and split_name['last_name'] != '':
                    output.data['last_name'] = split_name['last_name'].normal_form
                if 'middle_name' in split_name and split_name['middle_name'] != '':
                    output.data['middle_name'] = split_name['middle_name'].normal_form
                output.data[Entities.correspondance[key]]
                # print(blob)
            # else:
           

            if key == 'B-APT' :
                output.data[Entities.correspondance[key]] = ner[key]
                continue
                # ner['B-APT'] = ner['B-APT'].replace(' ', '')
            if key == 'B-ENT' :
                output.data[Entities.correspondance[key]] = ner[key]
                continue
                # ner['B-ENT'] = ner['B-ENT'].replace(' ', '')
            if key == 'B-LVL' :
                output.data[Entities.correspondance[key]] = ner[key]
                continue
                # ner['B-LVL'] = ner['B-LVL'].replace(' ', '')
            if key == 'B-HSE' :
                output.data[Entities.correspondance[key]] = ner[key]
                continue

            output.data[Entities.correspondance[key]] = ' '.join(ner[key])
        #print(output)
        return output        

    def add_regex_number(self, number: dict) -> None:
        # update if only regex found something
        # if len(number) != 0:
        self.data['phone_number'] = number['B-TEL']

    def add_regex_c_readings(self, c_readings: dict) -> None:
        if 'Горячая' in c_readings:
            self.data['hot_water'] = c_readings['Горячая']
        if 'Холодная' in c_readings:
            self.data['electricity'] = c_readings['Холодная']
        if 'Электро' in c_readings:
            self.data['cold_water'] = c_readings['Электро']

current_dir = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(current_dir, 'models', 'ner', 'model.tar')
DICT_PATH = os.path.join(current_dir, 'models', 'ner', 'tag.dict')

class Validator:
    
    def __init__(self, model_path=MODEL_PATH, dict_path=DICT_PATH):
        self.phone_number_regex = re.compile(r'(?:\+7|8)[\s-]?\(?\d{3}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}')
        # self.counter_reading_regex_water = re.compile(r'(\d{2,5}).*горяч[аеу][яюй] вод[уаеы]|горяч[аеу][яюй] вод[уаеы].*?(\d{2,5})', re.IGNORECASE)
        # self.counter_reading_regex_lite = re.compile(r'(\d{2,7}).*свет[ау]?|\bсвет[ау]?\b.*?(\d{2,7})', re.IGNORECASE)
        # self.counter_reading_regex_water_cold = re.compile(r'(\d{2,5}).*холодн[ауо][яюй] вод[уаеы]|холодн[ауо][яюй] вод[уаеы].*?(\d{2,5})', re.IGNORECASE)
        # self.if_counter = re.compile(r'(\d{2,5}).*холодн[ауо][яюй] вод[уаеы]|холодн[ауо][яюй] вод[уаеы].*?(\d{2,5})', re.IGNORECASE)
        self.regex_counter_patterns = {
            r"\b(?:гор(?:ячей|ячую|ячая|ячую|\.|)\s+вод(?:а|у|ы|\.|)|ГВС|ГВ|г\.\s?в\.|г\.\s?в\.\s?c\.)\s*[:-]{,1}\s*(\d{1,4}[\.,]?\d{,4})\b|"+\
            r"(\d{1,4}[\.,]?\d{,4})\s*[:-]{,1}\s*(?:гор(?:ячей|ячую|ячая|ячую|\.|)\s+вод(?:а|у|ы|\.|)|ГВС|ГВ|г\.\s?в\.|г\.\s?в\.\s?с\.)": "Горячая",
            r"\b(?:хол(?:одной|одную|одная|одную|\.|од|)\s+вод(?:а|у|ы|\.|)|ХВС|ХВ|х\.\s?в\.|х\.\s?в\.\s?c\.)\s*[:-]{,1}\s*(\d{1,4}[\.,]?\d{,4})\b|"+\
            r"\b(\d{1,4}[\.,]?\d{,4})\b\s*[:-]{,1}\s*\b(?:хол(?:одной|одную|одная|одную|\.|од|)\s+вод(?:а|у|ы|\.|)|ХВС|ХВ|х\.\s?в\.|х\.\s?в\.\s?c\.)\b": "Холодная",
            r"\b(?:холодн(?:ой|ую|ая|ую)\s+вод(?:а|у|ы)|ХВС|ХВ)\b\s*[:-]{,1}\s*([\d\.,]{1,8})\b|\b([\d\.,]{1,8})\b\s*[:-]{,1}\s*\b(?:холодн(?:ой|ую|ая|ую)\s+вод(?:а|у|ы)|ХВС|ХВ)\b": "Холодная",
            r"\b(?:свет(?:а|у|е|)|электроэнерги[яиюй]|электричество|эл\s?-\s?во|эл\s?-\s?гия)\b\s*[:-]{,1}\s*(\d{1,6}[\.,]?\d{,3})\b|\b(\d{1,6}[\.,]?\d{,3})\b\s*[:-]{,1}\s*\b(?:свет(?:а|у|е|)|электроэнерги[яиюй]|электричество|эл\s?-\s?во|эл\s?-\s?гия)": "Электро"
        }
        #self.current_dir = os.path.dirname(os.path.abspath(__file__))
        #self.dict_path = os.path.join(ner_path, 'tag.dict')
        #self.model_path = os.path.join(ner_path,'model.tar')


        self.model_config = parse_config('ner_ontonotes_bert')
        self.model_config['chainer']['pipe'][1]['load_path'] = dict_path
        self.model_config['chainer']['pipe'][1]['save_path'] = dict_path
        self.model_config['chainer']['pipe'][2]['load_path'] = model_path
        self.model_config['chainer']['pipe'][2]['save_path'] = model_path
        self.ner_model = build_model(self.model_config)
        

    def extract_all_entities(self, text: str) -> Entities:
        Entities.data : dict = {
            'apartment': '',
            'building': '',
            'street': '',
            'entrance': '',
            'phone_number': '',
            'floor': '',
            'fullname': '',
            'first_name': '',
            'last_name': '',
            'middle_name': '',
            'keywords': '',
            'hot_water': '',
            'cold_water': '',
            'electricity': ''
        }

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
        dictionary = {'B-TEL': matches if matches else ''}

        return dictionary
    
    def split_string(self, input_string):
        words = input_string.split()  # Разделение строки на слова
        substrings = []  # Список подстрок
        current_substring = ''  # Текущая подстрока

        for word in words:
            if len(word) > 512:
                raise ValueError("Длина слова превышает 512 символов")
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
        if 'B-APT' in dictionary:
            for string in dictionary['B-APT']:
                if string.isdigit():
                    dictionary['B-APT'] = string
                    break
        if 'B-HSE' in dictionary:
            for string in dictionary['B-HSE']:
                if string.isdigit():
                    dictionary['B-HSE'] = string
                    break
        if 'B-LVL' in dictionary:
            for string in dictionary['B-LVL']:
                if string.isdigit():
                    dictionary['B-LVL'] = string
                    break
        if 'B-ENT' in dictionary:
            for string in dictionary['B-ENT']:
                if string.isdigit():
                    dictionary['B-ENT'] = string
                    break

        return dictionary
    
    def extract_counter_readings(self, text):
        """Извлекает показания счетчиков из текста.
        Возвращает набор цифр - показания
        """
        readings = {}
        for regex_pattern, name in self.regex_counter_patterns.items():
            match = re.search(regex_pattern, text, flags=re.IGNORECASE)
            if match:
                readings[name] = match.group()

        entities = {"Горячая":None, "Холодная":None, "Электро":None}
        if readings:
            for name, value in readings.items():
                match = re.search(r'\d+(?:[.,]\d+)?', value)
                if match:
                    val = match.group()
                    val = re.sub(r',', r'.', val, count=1)
                    extracted_number = float(val)
                    
                    entities[name] = extracted_number
        return entities
    
def parse_fio(fio_string):
    # Создаем экземпляр морфологического анализатора
    morph = MorphAnalyzer()
    
    # Разбиваем строку на отдельные части ФИО
    fio_parts = fio_string.split()
    
    # Инициализируем словарь для хранения результатов
    result = {
        'first_name': '',
        'last_name': '',
        'middle_name': ''
    }
    
    # Проходим по каждой части ФИО и анализируем ее
    for part in fio_parts:
        # Получаем нормализованную форму слова
        normalized = morph.parse(part)[0]
        # normalized = morph.parse(part)[0].normal_form
        # Определяем категорию слова
        if 'Name' in normalized.tag:
            result['first_name'] = normalized
        elif 'Surn' in normalized.tag:
            result['last_name'] = normalized
        elif 'Patr' in normalized.tag:
            result['middle_name'] = normalized
    
    return result


# a = Validator()
# text = 'хочу передать показания холодной вода 1505, горячей воды: 7553 и свет - 55'
# a.extract_all_entities(text)