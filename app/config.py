from functools import lru_cache
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    OPENAI_API_KEY: str
    OPENAI_API_URL: str
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPEN_METEO_BASE_URL: str
    OPEN_METEO_GEOCODE_BASE_URL: str

    class Config:
        env_file = ".env.local"
        env_file_encoding = "utf-8"
    
@lru_cache()
def get_settings() -> Settings:
    return Settings()