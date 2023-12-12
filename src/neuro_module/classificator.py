import re
import torch
import transformers
from torch import nn
from typing import Any, Union
from transformers import BertModel

BERT_PATH = 'models/classifier/bert_model_v1_03052023_8(f1_weighted)'
REGEXP_PATH = 'models/classifier/regex_model.txt'
TOKENIZER_PATH = 'models/bert_tokenizer_v1_03052023/'

class BertClassifier(nn.Module):
    
    def init(self, dropout=0.5):
        super(BertClassifier, self).init()

        use_cuda = torch.cuda.is_available()
        device = torch.device("cuda:0" if use_cuda else "cpu")

        self.bert = BertModel.from_pretrained(BERT_PATH).to(device)
        self.dropout = nn.Dropout(dropout)
        self.linear = nn.Linear(768, 9).to(device)
        self.relu = nn.ReLU()

    def forward(self, input_id, mask):

        _, pooled_output = self.bert(input_ids= input_id, attention_mask=mask,return_dict=False)
        dropout_output = self.dropout(pooled_output)
        linear_output = self.linear(dropout_output)
        final_layer = self.relu(linear_output)

        return final_layer

# дублирование класса для загрузки моделей (костыль)
import __main__
setattr(__main__, "BertClassifier", BertClassifier)

class Classificator:
    def __init__(self, bert_path=BERT_PATH, regexp_path=REGEXP_PATH, 
    tokenizer_path=TOKENIZER_PATH, prefere_device='cpu') -> None:
        use_cuda = torch.cuda.is_available()
        self.device = torch.device("cuda:0" if use_cuda and (prefere_device == 'cuda') else "cpu")

        self.load_ai_model(bert_path)
        self.load_regex_model(regexp_path)
        self.load_tokenizer(tokenizer_path)
        self.counter = r'\b(ГВ|ХВ|ХВС|ГВС|показан(ия|и(ям|ями|е|ю|й|ях|ю))|переда(ча|ть|ю(щ(ая|его|ему|ими|их|им|ую|ей)|ем(ых|ой|ыми|ую|ем|им))))\b'
    
    # def load_ai_model(self, path) -> None:
    #     """Загрузка ИИ-модели классификации на GPU.

    #     Raises:
    #         OSError: Ошибка при загрузке файлов модели из файлового хранилища.
    #         RuntimeError: Ошибка при загрузке модели на GPU
    #     """
    #     try:
           
    #         # загрузка модели на GPU
    #         # self.ai_model = torch.load('/home/voronin/chatbot/classifier/bert_model_v1_03052023_8(f1_weighted)').to('cuda')
    #         self.ai_model = torch.load(path)
    #         self.ai_model.eval()
    #         print('модель загружена успешно?')
    #     except OSError as e:
    #         raise OSError(f"Ошибка при загрузке файлов модели: {e}")
    #     except RuntimeError as e:
    #         raise RuntimeError(f"Ошибка при загрузке модели на GPU: {e}")

    def load_ai_model(self, model_path) -> None:
        """Загрузка ИИ-модели классификации на GPU или CPU.

        Raises:
            OSError: Ошибка при загрузке файлов модели из файлового хранилища.
            
            RuntimeError: Ошибка при загрузке модели на GPU или CPU
        """
        try:
            # попытка загрузить модель на GPU
            #use_cuda = torch.cuda.is_available()
            #device = torch.device("cuda:0" if use_cuda else "cpu")
            self.ai_model = torch.load(model_path, map_location=self.device)
            self.ai_model.eval()
        except (OSError, RuntimeError) as e:
            print(f"Ошибка при загрузке модели на GPU: {e}")
            try:
                # попытка загрузить модель на CPU
                self.ai_model = torch.load(model_path, map_location='cpu')
                self.ai_model.eval()
            except (OSError, RuntimeError) as e:
                raise RuntimeError(f"Ошибка при загрузке модели: {e}")
            
    def load_regex_model(self, regexp_path) -> None:
        """Загрузка rule-based модели классификации.

        Raises:
            OSError: Ошибка при загрузке файлов модели из файлового хранилища 
        """
        try:
            # загрузка файло регулярок
            with open(regexp_path, 'r') as f:
                self.regex_model = [re.compile(line.strip()) for line in f.readlines()]
            
        except OSError as e:
            raise OSError(f"Ошибка при загрузке файлов модели: {e}")

    def load_tokenizer(self, tokenizer_path) -> None:
        """Загрузка сохраненного токенизатора.

        Raises:
            OSError: Ошибка при загрузке файлов токенизатора из файлового хранилища 
        """
        try:
            # загрузка сохраненного токенизатора
            self.tokenizer = transformers.AutoTokenizer.from_pretrained(tokenizer_path)
        except OSError as e:
            raise OSError(f"Ошибка при загрузке файлов токенизатора: {e}")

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
        if not isinstance(input, (str, int, float)):
            raise TypeError("Некорректный формат последовательности. Допустимые форматы: str, int, float.")
        return str(input)

    def preprocess_input(self, input: str) -> torch.Tensor:
        """Токенизация и преобразование входной последовательности.

        Args:
            input (str): Входная последовательность

        Returns:
            torch.Tensor: Тензор, содержащий токенизированную и преобразованную последовательность
        """
        inputs = self.tokenizer.encode_plus(
            input,
            add_special_tokens=True,
            max_length=512,
            padding='max_length',
            truncation=True,
            return_tensors='pt'
        )
        return inputs['input_ids'].to(self.device)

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
        
        input = self.validate_input(input)
        match_counter = re.search(self.counter, input, re.IGNORECASE)
        if match_counter:
            return 5
        for idx, regex in enumerate(self.regex_model):
            if regex.match(input):
                return idx+8
            
        #use_cuda = torch.cuda.is_available()
        #device = torch.device("cuda" if use_cuda else "cpu")

        input_ids = torch.tensor([self.tokenizer.encode(input, add_special_tokens=True)])
        attention_mask = torch.ones_like(input_ids)

        with torch.no_grad():
            mask = attention_mask.to(self.device)
            input_id = input_ids.squeeze(1).to(self.device)

            output = self.ai_model(input_id, mask)

            pred_label = output.argmax(dim=1).item()

        return pred_label
