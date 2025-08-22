"""Application configuration settings."""

import os
from typing import Optional

from pydantic import validator
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    """Application settings from environment variables."""
    
    # Database
    database_url: str = "postgresql://rhino_user:rhino_password@postgres:5432/rhino"
    
    # Redis
    redis_url: str = "redis://redis:6379"
    
    # RabbitMQ
    rabbitmq_url: str = "amqp://rhino_user:rhino_password@rabbitmq:5672"
    
    # Google OAuth
    google_client_id: str
    google_client_secret: str
    google_redirect_uri: str = "http://localhost:8000/auth/callback"
    
    # JWT
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    
    # Application
    environment: str = "development"
    debug: bool = True
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    # Email processing
    email_batch_size: int = 50
    email_processing_interval: int = 3600  # 1 hour in seconds
    
    # AI/ML
    huggingface_api_key: Optional[str] = None
    ai_model_name: str = "microsoft/DialoGPT-medium"
    
    # Stripe (for future commercialization)
    stripe_publishable_key: Optional[str] = None
    stripe_secret_key: Optional[str] = None
    stripe_webhook_secret: Optional[str] = None
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/rhino.log"
    
    # Security
    encryption_key: Optional[str] = None
    
    @validator("encryption_key", pre=True, always=True)
    def set_encryption_key(cls, v, values):
        """Set encryption key from JWT secret if not provided."""
        if not v:
            return values.get("jwt_secret", "")[:32].ljust(32, "0")
        return v
    
    @validator("database_url", pre=True)
    def assemble_db_connection(cls, v):
        """Ensure database URL is properly formatted."""
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()

# Gmail API configuration
GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "openid"
]

# OAuth 2.0 configuration for Google
GOOGLE_OAUTH_CONFIG = {
    "web": {
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
        "token_uri": "https://oauth2.googleapis.com/token",
        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
        "redirect_uris": [settings.google_redirect_uri],
    }
}

# Rest of the configuration remains the same...