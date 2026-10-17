from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    supabase_url: str
    supabase_publishable_key: str
    supabase_secret_key: str
    gemini_api_key: str
    gemini_modelo: str = "gemini-3.6-flash"
    precio_cita: float = 80.00
    reniec_api_token: str

    model_config = SettingsConfigDict(env_file=RAIZ / ".env", extra="ignore")


settings = Settings()