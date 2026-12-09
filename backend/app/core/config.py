from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite+aiosqlite:///./careeriq.db"
    secret_key: str = "dev-only-change-me"
    cors_origins: str = "http://localhost:5173"
    demo_mode: bool = True
    gemini_api_key: str = ""
    gemini_model: str = ""
    xai_api_key: str = ""
    grok_model: str = ""
    primary_provider: str = "gemini"
    max_upload_mb: int = 5

settings = Settings()
