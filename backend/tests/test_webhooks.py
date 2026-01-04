"""
Unit tests for webhook signature verification
"""
import pytest
import hmac
import hashlib
import json
from routers.webhooks import verify_whatsapp_webhook, validate_mpesa_webhook


class TestWhatsAppWebhookVerification:
    """Test WhatsApp webhook signature verification"""
    
    def test_verify_valid_signature(self):
        """Test verification with valid signature"""
        secret = "test_secret"
        payload = b'{"test": "data"}'
        
        # Generate valid signature
        signature = hmac.new(
            secret.encode('utf-8'),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        # Mock settings
        from unittest.mock import patch
        with patch('routers.webhooks.settings') as mock_settings:
            mock_settings.whatsapp_webhook_secret = secret
            mock_settings.whatsapp_token = secret
            
            result = verify_whatsapp_webhook(payload, f"sha256={signature}")
            assert result is True
    
    def test_verify_invalid_signature(self):
        """Test verification with invalid signature"""
        secret = "test_secret"
        payload = b'{"test": "data"}'
        invalid_signature = "invalid_signature"
        
        from unittest.mock import patch
        with patch('routers.webhooks.settings') as mock_settings:
            mock_settings.whatsapp_webhook_secret = secret
            mock_settings.whatsapp_token = secret
            
            result = verify_whatsapp_webhook(payload, f"sha256={invalid_signature}")
            assert result is False
    
    def test_verify_missing_signature(self):
        """Test verification with missing signature"""
        payload = b'{"test": "data"}'
        
        result = verify_whatsapp_webhook(payload, "")
        assert result is False


class TestMpesaWebhookValidation:
    """Test M-Pesa webhook data validation"""
    
    def test_validate_valid_mpesa_webhook(self):
        """Test validation with valid M-Pesa webhook structure"""
        data = {
            "Body": {
                "stkCallback": {
                    "ResultCode": 0,
                    "ResultDesc": "Success",
                    "MerchantRequestID": "test_merchant_id",
                    "CheckoutRequestID": "test_checkout_id"
                }
            }
        }
        
        result = validate_mpesa_webhook(data)
        assert result is True
    
    def test_validate_invalid_mpesa_webhook(self):
        """Test validation with invalid M-Pesa webhook structure"""
        data = {
            "Body": {
                "stkCallback": {
                    "ResultCode": 0
                    # Missing required fields
                }
            }
        }
        
        result = validate_mpesa_webhook(data)
        assert result is False
    
    def test_validate_missing_body(self):
        """Test validation with missing Body"""
        data = {}
        
        result = validate_mpesa_webhook(data)
        assert result is False

