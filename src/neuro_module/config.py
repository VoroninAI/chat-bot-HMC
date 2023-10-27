import re
import ast
from pathlib import Path
from pydantic import BaseSettings

class ModuleSettings(BaseSettings):
    RMQ_HOST: str
    RMQ_VHOST: str
    RMQ_USER: str
    RMQ_PWD: str 
    RMQ_TCP_PORT: int 
    TLS_SECURE: bool 
    TLS_CN: str 
    TLS_DIR: str 
    RMQ_TLS_PORT: int 
    RMQ_DRIVERS_E: str
    RMQ_CONTROLLER_E: str
    RMQ_NNDRIVER_K: str
    RMQ_NNDRIVER_Q: str
    RMQ_RKDRIVER_K: str
    RMQ_RKDRIVER_Q: str
    RMQ_CONTROLLER_K: str 
    RMQ_CONTROLLER_Q: str
    HB_TIMEOUT: int
    BC_TIMEOUT: int
    NN_DIR: str
    CLS_NN: str
    CLS_REGEX: str
    TOKENIZER: str
    NER_BASE: str
    NER_DICT: str
    NER_MODEL: str

def get_env_file_data():
    filename = str(Path(__file__).resolve().parent.joinpath('.env'))
    with open(filename, mode='r') as file:
        lines = [line.rstrip() for line in file]

    data = dict()

    for line in lines:
        name, value = re.split(r'=', line, maxsplit=1)
        data.update({str(name): ast.literal_eval(value)})

    return data

settings = ModuleSettings(**get_env_file_data())