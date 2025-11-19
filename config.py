from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # EVE Online Configuration
    home_station_id: int = 60003760  # Default to Jita 4-4
    jita_station_id: int = 60003760  # Jita 4-4 CNAP
    home_structure_id: Optional[int] = None  # For player structures

    # ESI API Configuration
    esi_base_url: str = "https://esi.evetech.net/latest"
    esi_datasource: str = "tranquility"

    # EVE SSO OAuth2 Configuration
    eve_client_id: str = ""
    eve_client_secret: str = ""
    eve_callback_url: str = "http://localhost:8000/auth/callback"
    eve_sso_url: str = "https://login.eveonline.com"

    # Session/Security
    secret_key: str = "your-secret-key-change-this-in-production"

    # API Settings
    api_timeout: int = 30
    cache_duration: int = 300  # 5 minutes

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
