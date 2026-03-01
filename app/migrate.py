from __future__ import annotations

from alembic import command
from alembic.config import Config

from app.config import settings


def run_migrations() -> None:
    """Run Alembic migrations up to head.

    This is used on application startup so the project can be started locally
    with minimal steps.
    """

    cfg = Config("alembic.ini")
    cfg.set_main_option("script_location", "alembic")
    cfg.set_main_option("sqlalchemy.url", settings.database_url)

    command.upgrade(cfg, "head")

