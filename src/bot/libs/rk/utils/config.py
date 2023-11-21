from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

class ModuleSettings(Settings):
    API_URL: str = 'https://beta-ads-dispatch-web.roskvartal.ru/publicApi/petrsu/chatbot/'
    API_KEY: str = '9DB8103D-B7D2-4C05-AC43-984C84405861'

settings = ModuleSettings()
