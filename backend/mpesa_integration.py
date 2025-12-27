import httpx
import base64
import json
from datetime import datetime
from typing import Dict, Optional
from config import settings

class MpesaIntegration:
    def __init__(self):
        self.consumer_key = settings.mpesa_consumer_key
        self.consumer_secret = settings.mpesa_consumer_secret
        self.shortcode = settings.mpesa_shortcode
        self.passkey = settings.mpesa_passkey
        self.environment = settings.mpesa_environment
        
        # Set URLs based on environment
        if self.environment == "production":
            self.base_url = "https://api.safaricom.co.ke"
        else:
            self.base_url = "https://sandbox.safaricom.co.ke"
    
    async def get_access_token(self) -> Optional[str]:
        """Get OAuth access token from M-Pesa API"""
        if not self.consumer_key or not self.consumer_secret:
            print("M-Pesa credentials not configured")
            return None
        
        try:
            # Encode credentials
            credentials = base64.b64encode(
                f"{self.consumer_key}:{self.consumer_secret}".encode()
            ).decode()
            
            headers = {
                "Authorization": f"Basic {credentials}",
                "Content-Type": "application/json"
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials",
                    headers=headers,
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data.get("access_token")
                else:
                    print(f"Failed to get M-Pesa access token: {response.status_code}")
                    return None
                    
        except Exception as e:
            print(f"Error getting M-Pesa access token: {e}")
            return None
    
    def generate_password(self) -> str:
        """Generate password for STK Push"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        password_string = f"{self.shortcode}{self.passkey}{timestamp}"
        password = base64.b64encode(password_string.encode()).decode()
        return password, timestamp
    
    async def initiate_stk_push(
        self,
        phone_number: str,
        amount: float,
        account_reference: str,
        transaction_desc: str,
        callback_url: str
    ) -> Dict:
        """Initiate M-Pesa STK Push payment"""
        
        # Get access token
        access_token = await self.get_access_token()
        if not access_token:
            return {
                "success": False,
                "error": "Failed to get access token"
            }
        
        # Generate password and timestamp
        password, timestamp = self.generate_password()
        
        # Format phone number (remove + and ensure it starts with 254)
        phone = phone_number.replace("+", "")
        if phone.startswith("0"):
            phone = "254" + phone[1:]
        elif not phone.startswith("254"):
            phone = "254" + phone
        
        # Prepare request payload
        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(amount),  # M-Pesa expects integer
            "PartyA": phone,
            "PartyB": self.shortcode,
            "PhoneNumber": phone,
            "CallBackURL": callback_url,
            "AccountReference": account_reference,
            "TransactionDesc": transaction_desc
        }
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/mpesa/stkpush/v1/processrequest",
                    json=payload,
                    headers=headers,
                    timeout=30
                )
                
                data = response.json()
                
                if response.status_code == 200 and data.get("ResponseCode") == "0":
                    return {
                        "success": True,
                        "checkout_request_id": data.get("CheckoutRequestID"),
                        "merchant_request_id": data.get("MerchantRequestID"),
                        "response_code": data.get("ResponseCode"),
                        "response_description": data.get("ResponseDescription"),
                        "customer_message": data.get("CustomerMessage")
                    }
                else:
                    return {
                        "success": False,
                        "error": data.get("ResponseDescription", "STK Push failed"),
                        "response_code": data.get("ResponseCode"),
                        "error_code": data.get("errorCode"),
                        "error_message": data.get("errorMessage")
                    }
                    
        except Exception as e:
            return {
                "success": False,
                "error": f"Network error: {str(e)}"
            }
    
    async def query_stk_status(self, checkout_request_id: str) -> Dict:
        """Query the status of an STK Push transaction"""
        
        # Get access token
        access_token = await self.get_access_token()
        if not access_token:
            return {
                "success": False,
                "error": "Failed to get access token"
            }
        
        # Generate password and timestamp
        password, timestamp = self.generate_password()
        
        payload = {
            "BusinessShortCode": self.shortcode,
            "Password": password,
            "Timestamp": timestamp,
            "CheckoutRequestID": checkout_request_id
        }
        
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/mpesa/stkpushquery/v1/query",
                    json=payload,
                    headers=headers,
                    timeout=30
                )
                
                data = response.json()
                
                return {
                    "success": response.status_code == 200,
                    "result_code": data.get("ResultCode"),
                    "result_desc": data.get("ResultDesc"),
                    "merchant_request_id": data.get("MerchantRequestID"),
                    "checkout_request_id": data.get("CheckoutRequestID"),
                    "response_code": data.get("ResponseCode")
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": f"Network error: {str(e)}"
            }
    
    def validate_callback(self, callback_data: Dict) -> Dict:
        """Validate and parse M-Pesa callback data"""
        try:
            stk_callback = callback_data.get("Body", {}).get("stkCallback", {})
            
            result_code = stk_callback.get("ResultCode")
            result_desc = stk_callback.get("ResultDesc")
            merchant_request_id = stk_callback.get("MerchantRequestID")
            checkout_request_id = stk_callback.get("CheckoutRequestID")
            
            # Parse callback metadata if payment was successful
            metadata = {}
            if result_code == 0:  # Success
                callback_metadata = stk_callback.get("CallbackMetadata", {}).get("Item", [])
                for item in callback_metadata:
                    name = item.get("Name")
                    value = item.get("Value")
                    if name and value is not None:
                        metadata[name] = value
            
            return {
                "success": result_code == 0,
                "result_code": result_code,
                "result_desc": result_desc,
                "merchant_request_id": merchant_request_id,
                "checkout_request_id": checkout_request_id,
                "amount": metadata.get("Amount"),
                "mpesa_receipt_number": metadata.get("MpesaReceiptNumber"),
                "transaction_date": metadata.get("TransactionDate"),
                "phone_number": metadata.get("PhoneNumber")
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to parse callback: {str(e)}"
            }

# Global instance
mpesa = MpesaIntegration()

# Simulation functions for development
async def simulate_mpesa_stk_push(phone_number: str, amount: float, transaction_id: str) -> dict:
    """Simulate M-Pesa STK Push for development"""
    # Check if real M-Pesa credentials are configured
    if settings.mpesa_consumer_key and settings.mpesa_consumer_key != "your_mpesa_consumer_key":
        # Use real M-Pesa API
        callback_url = f"{settings.api_url}/api/v1/webhooks/mpesa"
        result = await mpesa.initiate_stk_push(
            phone_number=phone_number,
            amount=amount,
            account_reference=transaction_id,
            transaction_desc=f"Payment for order {transaction_id}",
            callback_url=callback_url
        )
        return result
    else:
        # Simulate for development
        return {
            "success": True,
            "checkout_request_id": f"ws_CO_{transaction_id}",
            "response_code": "0",
            "response_description": "Success. Request accepted for processing",
            "customer_message": "Success. Request accepted for processing"
        }