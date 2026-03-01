import os


def get_env(name: str, default: str) -> str:
    value = os.getenv(name)
    return value if value not in (None, "") else default


class Settings:
    app_env: str = get_env("APP_ENV", "dev")
    session_secret: str = get_env("SESSION_SECRET", "dev-secret")
    database_url: str = get_env("DATABASE_URL", "sqlite+pysqlite:///./data/app.db")


settings = Settings()

