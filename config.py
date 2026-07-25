import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "EcoLoop AI Energy Optimizer"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DASHBOARD_PORT: int = 8050
    DEBUG: bool = True
    
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3"
    
    ENERGYPLUS_DIR: str = "C:/EnergyPlusV23-2-0"
    ENERGYPLUS_IDF_PATH: str = ""
    USE_ENERGYPLUS_SIMULATOR: bool = False
    
    SIMULATION_STEP_INTERVAL: float = 2.0
    DEFAULT_MODE: str = "AI"
    DATABASE_PATH: str = "ecoloop.db"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
