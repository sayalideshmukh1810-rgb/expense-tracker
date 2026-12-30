from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    check_email_deliverability: bool = True
    test_database_url: str | None = None
    cors_origins: list[str] = ["http://localhost:5173"]
    brevo_api_key: str | None = None
    email_sender: str | None = None
    email_sender_name: str = "Expense Tracker"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash"
    demo_enabled: bool = True
    

    


settings = Settings()