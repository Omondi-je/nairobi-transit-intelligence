"""
Application configuration via pydantic-settings.
"""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Runtime configuration loaded from environment."""
    
    backend_host: str = Field(default="0.0.0.0", alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    
    data_raw_path: str = Field(default="/app/data/raw", alias="DATA_RAW_PATH")
    data_processed_path: str = Field(default="/app/data/processed", alias="DATA_PROCESSED_PATH")
    
    model_checkpoint_path: str = Field(default="/app/models/checkpoints", alias="MODEL_CHECKPOINT_PATH")
    model_trained_path: str = Field(default="/app/models/trained", alias="MODEL_TRAINED_PATH")
    
    enable_traffic_integration: bool = Field(default=True, alias="ENABLE_TRAFFIC_INTEGRATION")
    enable_price_integration: bool = Field(default=True, alias="ENABLE_PRICE_INTEGRATION")
    
    nairobi_bounds: tuple = Field(default=(-1.5, 1.5, 36.5, 37.5))
    default_projection: str = Field(default="EPSG:32737")
    osm_buffer_km: float = Field(default=5.0)
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
