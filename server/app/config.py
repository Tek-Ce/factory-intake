from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://intake:intake@localhost:5432/intake"
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    gps_accuracy_threshold_m: float = 30.0
    picking_point_radius_m: float = 100.0
    reconciliation_tolerance_pct: float = 2.0
    super_admin_phone: str = "0700000000"
    super_admin_password: str = "admin123"
    super_admin_name: str = "System Admin"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
