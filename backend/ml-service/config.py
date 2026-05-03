from pydantic_settings import BaseSettings
from typing import Optional, List
from pydantic import Field, field_validator


class Settings(BaseSettings):
    """Application configuration settings"""
    
    # Database Configuration
    database_url: str = "postgresql://biorisk_user:password@localhost:5432/biorisk"
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "biorisk"
    redis_url: str = "redis://localhost:6379"
    
    # API Keys
    chembl_api_key: Optional[str] = None
    etox_api_key: Optional[str] = None
    
    # IBM Watson Configuration
    ibm_cloud_api_key: Optional[str] = None
    ibm_watsonx_project_id: Optional[str] = None
    watson_discovery_api_key: Optional[str] = None
    watson_discovery_url: Optional[str] = None
    discovery_project_id: Optional[str] = None
    
    # LLM Configuration
    llm_model_path: str = "models/llama-2-7b"
    llm_model_id: str = "ibm/granite-13b-chat-v2"
    llm_max_tokens: int = 2000
    llm_temperature: float = 0.7
    llm_top_p: float = 0.9
    llm_repetition_penalty: float = 1.1
    
    # Application Settings
    app_name: str = "BioRisk Analyzer ML Service"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"
    
    # CORS Settings (can be comma-separated string from env or list)
    cors_origins: List[str] = ["http://localhost:3000", "http://localhost:8000", "http://localhost:80"]

    @field_validator('cors_origins', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string or list"""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(',')]
        return v
    
    # Model Paths
    toxicity_model_path: str = "models/toxicity/model.pt"
    adr_model_path: str = "models/adr/model.pt"
    ddi_model_path: str = "models/ddi/model.pt"
    
    # Analysis Settings
    max_concurrent_analyses: int = 10
    analysis_timeout: int = 300  # seconds
    
    class Config:
        # Look for .env in multiple locations
        env_file = [".env", "../.env", "../../.env"]
        env_file_encoding = 'utf-8'
        case_sensitive = False
        extra = 'ignore'  # Ignore extra fields in .env


settings = Settings()

# Made with Bob
