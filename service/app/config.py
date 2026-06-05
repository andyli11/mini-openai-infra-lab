import os
from dataclasses import dataclass


@dataclass(frozen=True)  # frozen = True makes class immutable
class Settings:
    app_env: str = os.getenv("APP_ENV", "dev")
    service_name: str = os.getenv("SERVICE_NAME", "mini-openai-infra-lab")
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql://infra:infra@localhost:5432/infra_lab",
    )


settings = Settings()
