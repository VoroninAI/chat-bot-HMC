import sys
from pathlib import Path
sys.path.insert(0, str(Path(*Path(__file__).resolve().parent.parent.parts)))
sys.path.insert(1, str(Path(*Path(__file__).resolve().parent.parent.parts)) + '/src')

import pytest

from src.neuro_module.classificator import Classificator

@pytest.fixture(scope='module')
def clf():
    clf = Classificator()

    return clf