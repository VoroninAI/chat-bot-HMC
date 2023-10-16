import re
from deeppavlov import build_model
from pathlib import Path
from deeppavlov.core.commands.utils import parse_config
from typing import Any, Union
from dataclasses import dataclass, field
from config import settings

#disable warnings
import warnings
warnings.filterwarnings("ignore")

# disable packages logging
import torch
import transformers
import logging

logging.getLogger('deeppavlov').setLevel(logging.FATAL)
logging.getLogger('transformers').setLevel(logging.FATAL)
logging.getLogger('torch').setLevel(logging.FATAL)

from dataclasses import dataclass, field

class Entities:
    skips: tuple = ('O')
    continues: tuple = ('I', 'I-PER')

    data: dict = {
        'apartment': '',       # номер квартиры
        'building': '',        # номер дома
        'street': '',          # улица
        'entrance': '',        # подъезд
        'phone_number': '',    # телефон
        'floor': '',           # этаж
        'fullname': '',        # ФИО
        'keywords': '',        # ключевые слова
        'counter_readings': '' # показания счетчиков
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
    def from_ner(cls, ner: dict[str, str]) -> 'Entities':
        output = cls()
    
        current_tag = None
        for token in ner.keys():
            # skip "O" tag
            if ner[token] not in Entities.skips:
                # process "I*" tags
                if ner[token] in Entities.continues:
                    attr_name = Entities.correspondance[current_tag]
                    output.data[attr_name] += ' '
                    output.data[attr_name] += token
                # process start tags
                else:
                    attr_name = Entities.correspondance[ner[token]]
                    current_tag = ner[token]
                    if len(output.data[attr_name]) == 0:
                        output.data[attr_name] += token
                    else:
                        output.data[attr_name] += ' '
                        output.data[attr_name] += token

        return output        

    def add_regex_number(self, number: str) -> None:
        # update if only regex found something
        if len(number) != 0:
            self.data['phone_number'] = number

    def add_regex_c_readings(self, c_readings: str) -> None:
        self.data['counter_readings'] = c_readings

class Validator:
    def __init__(self, base_path: Path):
        self.phone_number_regex = re.compile(r'(?:\+7|8)[\s-]?\(?(\d{3})\)?[\s-]?(\d{3})[\s-]?(\d{2})[\s-]?(\d{2})')
        self.counter_reading_regex = re.compile(r'(?:показания|пок)?\s*[.:-]?\s*\d{5,10}', re.IGNORECASE)

        self.model_config = parse_config(settings.NN_DIR + settings.NER)
        
        self.model_config['chainer']['pipe'][1]['save_path'] = str(base_path) + '/models/tag.dict'
        self.model_config['chainer']['pipe'][1]['load_path'] = str(base_path) + '/models/tag.dict'
        self.model_config['chainer']['pipe'][2]['save_path'] = str(base_path) + '/models/dp.pth.tar'
        self.model_config['chainer']['pipe'][2]['load_path'] = str(base_path) + '/models/dp.pth.tar'

        self.ner_model = build_model(self.model_config)

    def extract_all_entities(self, text: str) -> dict[str, str]:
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
        phone_number = ''
        match = self.phone_number_regex.search(text)
        if match:
            # phone_number = match.group(0).replace(" ", "")
            # phone_number = phone_number.replace("-", "")
            # phone_number = phone_number.replace("(", "")
            # phone_number = phone_number.replace(")", "")
            # phone_number = phone_number.replace("+", "")
            phone_number = re.sub(r'\D', '', match.group(0))
        return phone_number
    
    def extract_bio_entities(self, text):
        """Извлекает из текста все найденные с помощью NER модели сущности.
        Возвращает найденные сущности в виде словаря {'текст':"метка"}

        """
        bio_entities = self.ner_model([text]) # метод для извлечения сущностей с помощью NER модели

        # for i in len(bio_entities[1][0]):
        #     if bio_entities[1][0][i] != 'O':       
        #         # bio_entities[0][i] = '***'
                
        #         text = text.replace(bio_entities[0][0][i], '***', 1)
        tokens = bio_entities[0][0] # текст
        labels = bio_entities[1][0] # метки
        dictionary = {token: label for token, label in zip(tokens, labels)}

        return dictionary
    
    def extract_counter_readings(self, text):
        """Извлекает показания счетчиков из текста.
        Возвращает набор цифр - показания
        """

        # counter_readings = []
        string_counter = ''
        matches = self.counter_reading_regex.findall(text)
        if matches:
            for match in matches:
            # counter_readings.append(str(match))
                string_counter = str(match)
            string_counter = re.search(r'\d+', string_counter).group()
        return str(string_counter)

#v = Validator(Path('/', 'home', 'blazinghorizon', 'chatbot', 'src', 'neuro_module'))
