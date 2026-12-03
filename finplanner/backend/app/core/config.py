from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "FinPlanner"
    database_url: str = "sqlite:///./finplanner.db"

    class Config:
        env_file = ".env"


settings = Settings()