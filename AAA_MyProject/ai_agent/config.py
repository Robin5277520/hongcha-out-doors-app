from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # LLM
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"

    # 百度地图
    baidu_map_ak: str = ""

    # 天气（和风天气）
    weather_api_key: str = ""
    weather_api_host: str = "devapi.qweather.com"

    # 飞猪 FlyAI
    flyai_api_key: str = ""

    class Config:
        extra = "ignore"
        env_file = ".env"
        env_file_encoding = "utf-8"

@lru_cache()
def get_settings() -> Settings:
    return Settings()
