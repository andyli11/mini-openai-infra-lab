import os
from dataclasses import dataclass


def _float_env(name: str, default: float) -> float:
    raw_value = os.getenv(name)

    if raw_value is None:
        value = default
    else:
        try:
            value = float(raw_value)
        except ValueError as exc:
            raise ValueError(f"{name} must be a float, got {raw_value!r}") from exc

    if value <= 0:
        raise ValueError(f"{name} must be greater than 0, got {value!r}")

    return value


# frozen=True makes the dataclass immutable, which is a good practice for configuration settings
@dataclass(frozen=True)
class Settings:
    app_env: str = os.getenv("APP_ENV", "dev")
    service_name: str = os.getenv("SERVICE_NAME", "mini-openai-infra-lab")
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql://infra:infra@localhost:5432/infra_lab",
    )

    # timeouts make failues bounded and observable
    database_connect_timeout_seconds: float = _float_env(
        "DATABASE_CONNECT_TIMEOUT_SECONDS",
        5.0,
    )
    database_acquire_timeout_seconds: float = _float_env(
        "DATABASE_ACQUIRE_TIMEOUT_SECONDS",
        2.0,
    )
    database_query_timeout_seconds: float = _float_env(
        "DATABASE_QUERY_TIMEOUT_SECONDS",
        2.0,
    )
    slow_request_threshold_ms: float = _float_env(
        "SLOW_REQUEST_THRESHOLD_MS",
        250.0,
    )


settings = Settings()
