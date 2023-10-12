from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

class ModuleSettings(Settings):
    LINK: str = 'https://beta-ads-dispatch-web.roskvartal.ru/publicApi/petrsu/chatbot/'
    # RMQ_HOST: str
    # RMQ_VHOST: str
    # RMQ_USER: str
    # RMQ_PWD: str 
    # RMQ_TCP_PORT: int 
    # TLS_SECURE: bool 
    # TLS_CN: str 
    # TLS_DIR: str 
    # RMQ_TLS_PORT: int 
    # RMQ_DRIVERS_E: str
    # RMQ_CONTROLLER_E: str
    # RMQ_NNDRIVER_K: str
    # RMQ_NNDRIVER_Q: str
    # RMQ_RKDRIVER_K: str
    # RMQ_RKDRIVER_Q: str
    # RMQ_CONTROLLER_K: str 
    # RMQ_CONTROLLER_Q: str
    # HB_TIMEOUT: int
    # BC_TIMEOUT: int
    # CLS_NN_PATH: str
    # CLS_REGEX_PATH: str
    # TOKENIZER_PATH: str

settings = ModuleSettings()
