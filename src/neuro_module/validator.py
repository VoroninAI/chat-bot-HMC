import re
import os
from deeppavlov import train_model, build_model
from deeppavlov.core.commands.utils import parse_config

class Validator:
    
    def __init__(self):
        # self.phone_number_regex = re.compile(r'(\+7|8)\s*\d{3}\s*\d{3}\s*\d{2}\s*\d{2}')
        self.phone_number_regex = re.compile(r'(?:\+7|8)[\s-]?\(?(\d{3})\)?[\s-]?(\d{3})[\s-]?(\d{2})[\s-]?(\d{2})')
        # self.counter_reading_regex = re.compile(r'\d{5,10}')
        self.counter_reading_regex = re.compile(r'(?:показания|пок)?\s*[.:-]?\s*\d{5,10}', re.IGNORECASE)
        #self.counter_reading_regex = re.compile(r'показания\D*(\d{5,10})')
        self.model_config = parse_config('ner_ontonotes_bert')
        self.model_config['chainer']['pipe'][2]['load_path'] = '/home/voronin/chatbot/ner/dp'
        self.ner_model = build_model(self.model_config)
        
    def extract_phone_number(self, text):
        """Извлекает номер телефона из текста.
            Возвращает найденный номер / номера в виде строки 
        """
        phone_number = None
        match = self.phone_number_regex.search(text)
        if match:
            # phone_number = match.group(0).replace(" ", "")
            # phone_number = phone_number.replace("-", "")
            # phone_number = phone_number.replace("(", "")
            # phone_number = phone_number.replace(")", "")
            # phone_number = phone_number.replace("+", "")
            phone_number = re.sub(r'\D', '', match.group(0))
        return phone_number
    
    def remove_bio_entities(self, text):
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
