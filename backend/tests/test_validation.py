"""
Unit tests for validation utilities
"""
import pytest
from fastapi import HTTPException
from validation import (
    sanitize_string,
    validate_phone_number,
    validate_email,
    validate_price,
    validate_quantity,
    sanitize_object_id,
    validate_url
)


class TestSanitizeString:
    def test_sanitize_basic_string(self):
        result = sanitize_string("  hello world  ")
        assert result == "hello world"
    
    def test_sanitize_removes_html(self):
        result = sanitize_string("<script>alert('xss')</script>hello")
        assert result == "hello"
    
    def test_sanitize_max_length(self):
        with pytest.raises(HTTPException) as exc_info:
            sanitize_string("a" * 101, max_length=100)
        assert exc_info.value.status_code == 400
    
    def test_sanitize_empty_string(self):
        result = sanitize_string("")
        assert result == ""


class TestValidatePhoneNumber:
    def test_valid_kenyan_phone(self):
        result = validate_phone_number("+254712345678")
        assert result == "+254712345678"
    
    def test_invalid_phone_format(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_phone_number("0712345678")
        assert exc_info.value.status_code == 400
    
    def test_empty_phone(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_phone_number("")
        assert exc_info.value.status_code == 400


class TestValidateEmail:
    def test_valid_email(self):
        result = validate_email("test@example.com")
        assert result == "test@example.com"
    
    def test_email_lowercase(self):
        result = validate_email("TEST@EXAMPLE.COM")
        assert result == "test@example.com"
    
    def test_invalid_email(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_email("invalid-email")
        assert exc_info.value.status_code == 400
    
    def test_empty_email(self):
        result = validate_email("")
        assert result == ""


class TestValidatePrice:
    def test_valid_price(self):
        result = validate_price(100.50)
        assert result == 100.50
    
    def test_price_below_minimum(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_price(-10)
        assert exc_info.value.status_code == 400
    
    def test_price_above_maximum(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_price(20000000)
        assert exc_info.value.status_code == 400
    
    def test_price_rounding(self):
        result = validate_price(100.999)
        assert result == 101.0


class TestValidateQuantity:
    def test_valid_quantity(self):
        result = validate_quantity(10)
        assert result == 10
    
    def test_quantity_below_minimum(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_quantity(0)
        assert exc_info.value.status_code == 400
    
    def test_quantity_above_maximum(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_quantity(20000)
        assert exc_info.value.status_code == 400


class TestSanitizeObjectId:
    def test_valid_object_id(self):
        result = sanitize_object_id("507f1f77bcf86cd799439011")
        assert result == "507f1f77bcf86cd799439011"
    
    def test_invalid_object_id(self):
        with pytest.raises(HTTPException) as exc_info:
            sanitize_object_id("invalid-id")
        assert exc_info.value.status_code == 400
    
    def test_empty_object_id(self):
        with pytest.raises(HTTPException) as exc_info:
            sanitize_object_id("")
        assert exc_info.value.status_code == 400


class TestValidateUrl:
    def test_valid_http_url(self):
        result = validate_url("http://example.com")
        assert result == "http://example.com"
    
    def test_valid_https_url(self):
        result = validate_url("https://example.com/image.jpg")
        assert result == "https://example.com/image.jpg"
    
    def test_invalid_url_no_scheme(self):
        with pytest.raises(HTTPException) as exc_info:
            validate_url("example.com")
        assert exc_info.value.status_code == 400
    
    def test_empty_url(self):
        result = validate_url("")
        assert result == ""

