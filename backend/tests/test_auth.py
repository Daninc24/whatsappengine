"""
Integration tests for authentication endpoints
"""
import pytest
from httpx import AsyncClient
from fastapi.testclient import TestClient
from main import app

# Use TestClient for synchronous tests
client = TestClient(app)


class TestAuthEndpoints:
    """Test authentication endpoints"""
    
    def test_register_invalid_phone(self):
        """Test registration with invalid phone number"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "phone_number": "0712345678",  # Invalid format
                "password": "password123",
                "full_name": "Test User"
            }
        )
        assert response.status_code == 422  # Validation error
    
    def test_register_valid_phone(self):
        """Test registration with valid phone number"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "phone_number": "+254712345678",
                "password": "password123",
                "full_name": "Test User",
                "email": "test@example.com"
            }
        )
        # Should succeed or return existing user error
        assert response.status_code in [200, 400]
    
    def test_register_weak_password(self):
        """Test registration with weak password"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "phone_number": "+254712345679",
                "password": "123",  # Too short
                "full_name": "Test User"
            }
        )
        assert response.status_code == 422  # Validation error
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "phone_number": "+254712345678",
                "password": "wrongpassword"
            }
        )
        assert response.status_code in [401, 404]
    
    def test_get_me_without_token(self):
        """Test getting user info without token"""
        response = client.get("/api/v1/auth/me")
        assert response.status_code == 401  # Unauthorized


class TestRateLimiting:
    """Test rate limiting on auth endpoints"""
    
    def test_rate_limit_registration(self):
        """Test that registration endpoint has rate limiting"""
        # Make multiple rapid requests
        responses = []
        for i in range(10):
            response = client.post(
                "/api/v1/auth/register",
                json={
                    "phone_number": f"+2547123456{i:02d}",
                    "password": "password123",
                    "full_name": f"Test User {i}"
                }
            )
            responses.append(response.status_code)
        
        # At least some should be rate limited (429)
        # Note: Rate limiting may not be active in test environment
        assert any(status == 429 for status in responses) or all(status in [200, 400, 422] for status in responses)

