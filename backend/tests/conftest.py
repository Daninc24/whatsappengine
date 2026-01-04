"""
Pytest configuration and fixtures
"""
import pytest
from motor.motor_asyncio import AsyncIOMotorClient
from database import get_database
from config import settings

@pytest.fixture
def test_db():
    """Create a test database connection"""
    client = AsyncIOMotorClient(settings.mongodb_url)
    db = client[f"{settings.database_name}_test"]
    yield db
    # Cleanup: drop test database after tests
    client.drop_database(f"{settings.database_name}_test")
    client.close()

@pytest.fixture
def sample_user_data():
    """Sample user data for testing"""
    return {
        "phone_number": "+254712345678",
        "password": "testpassword123",
        "full_name": "Test User",
        "email": "test@example.com"
    }

@pytest.fixture
def sample_business_data():
    """Sample business data for testing"""
    return {
        "name": "Test Business",
        "whatsapp_number": "+254712345678",
        "location": "Nairobi, Kenya",
        "currency": "KES",
        "description": "Test business description"
    }

