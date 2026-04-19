from dataclasses import dataclass
import os

@dataclass
class Config:
    REDIS_API_BASE: str = os.getenv("REDIS_API_BASE", "https://api.redislabs.com/v1")
    SUBSCRIPTION_ID: str = os.getenv("SUBSCRIPTION_ID")
    API_KEY: str = os.getenv("X_API_KEY")
    API_SECRET: str = os.getenv("X_API_SECRET_KEY")
    CLUSTER_MODE_DATASET_LIMIT: int = os.getenv("CLUSTER_MODE_DATASET_LIMIT",70)

    SCALE_THRESHOLD_PERCENT: float = float(os.getenv("SCALE_THRESHOLD_PERCENT", "90"))
    SCALE_INCREMENT_PERCENT: float = float(os.getenv("SCALE_INCREMENT_PERCENT", "25"))
    CHECK_SUBSCRIPTION_INTERVAL_SECONDS: int = int(os.getenv("CHECK_SUBSCRIPTION_INTERVAL_SECONDS", "10"))

    DATASET_OVERPROVISION_THRESHOLD_PERCENT: float = float(os.getenv("OVERPROVISION_THRESHOLD_PERCENT", "40"))
    THROUGHPUT_OVERPROVISION_THRESHOLD_PERCENT: float = float(os.getenv("OVERPROVISION_THRESHOLD_PERCENT", "70"))

    DATASET_RECOMMENDATION_MULTIPLIER: float = float(os.getenv("DATASET_RECOMMENDATION_MULTIPLIER", "2"))

    WEBHOOK_URL: str = os.getenv("WEBHOOK_URL")

    REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", "30"))
    RETRY_BACKOFF_SECONDS: int = int(os.getenv("RETRY_BACKOFF_SECONDS", "2"))
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))

    REDIS_METADATA_HOST: str = os.getenv("REDIS_METADATA_HOST","127.0.0.1")
    REDIS_METADATA_PORT: int = int(os.getenv("REDIS_METADATA_PORT","6379"))

    TIMEZONE: str = os.getenv("TIMEZONE","Asia/Kolkata")

    ENABLE_UP_SCALING: bool = os.getenv("ENABLE_UP_SCALING",False)
    ENABLE_DOWN_SCALING: bool = os.getenv("ENABLE_DOWN_SCALING",False)
    ENABLE_OVER_PROVISION_ALERTS: bool = os.getenv("ENABLE_OVER_PROVISION_ALERTS",False)




config = Config()