from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    supabase_url: str
    supabase_publishable_key: str
    supabase_secret_key: str
    gemini_api_key: str
    gemini_modelo: str = "gemini-3.6-flash"
    groq_api_key: str = ""
    groq_modelo: str = "openai/gpt-oss-120b"
    anthropic_api_key: str = ""
    claude_modelo: str = "claude-haiku-5-5"
    precio_cita: float = 80.00
    mp_access_token: str = ""
    backend_url_publica: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:3000"
    reniec_api_token: str

    model_config = SettingsConfigDict(env_file=RAIZ / ".env", extra="ignore")


settings = Settings()