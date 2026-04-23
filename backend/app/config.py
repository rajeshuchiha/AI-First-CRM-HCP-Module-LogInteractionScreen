from pydantic_settings import BaseSettings, SettingsConfigDict
import os
from dotenv import load_dotenv

load_dotenv()   # for local dev

class Settings(BaseSettings):
    groq_api_key: str | None = os.environ.get("GROQ_API_KEY", None)
    groq_model: str = "gemma2-9b-it"
    database_url: str = "postgresql+psycopg://crm:crm@localhost:5432/ai_crm"
    frontend_origin: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")


settings = Settings()
