from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Database
    mongodb_url: str = "mongodb://localhost:27017"
    database_name: str = "whatsapp_commerce"
    
    # JWT
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # WhatsApp Business API
    whatsapp_token: Optional[str] = None
    whatsapp_phone_number_id: Optional[str] = None
    whatsapp_verify_token: str = "whatsapp_verify_token"
    whatsapp_webhook_secret: Optional[str] = None  # For signature verification
    
    # M-Pesa
    mpesa_consumer_key: Optional[str] = None
    mpesa_consumer_secret: Optional[str] = None
    mpesa_shortcode: Optional[str] = None
    mpesa_passkey: Optional[str] = None
    mpesa_environment: str = "sandbox"  # sandbox or production
    mpesa_webhook_secret: Optional[str] = None  # For webhook verification
    
    # Stripe
    stripe_secret_key: Optional[str] = None
    stripe_publishable_key: Optional[str] = None
    
    # App settings
    app_url: str = "http://localhost:8080"
    api_url: str = "http://localhost:8000"
    
    # Security settings
    allowed_origins: list = [
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "http://localhost:8081",
        "http://127.0.0.1:8081",
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ]
    rate_limit_per_minute: int = 60
    rate_limit_auth_per_minute: int = 5
    environment: str = "development"  # development, staging, production
    
    class Config:
        env_file = ".env"

settings = Settings()