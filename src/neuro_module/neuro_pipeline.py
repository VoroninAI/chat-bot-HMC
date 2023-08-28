from classificator import Classificator
from validator import Validator

class NeuroPipeline:
    def __init__(self):
        self.classificator = Classificator()
        self.validator = Validator()

    def classify(self):
        # predicted = self.classificator.predict(...)
        ...

    def extract_ner(self):
        # ner = self.validator...
        ...