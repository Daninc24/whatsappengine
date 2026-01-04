from fastapi import APIRouter, HTTPException, status, Request, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
import json
import hmac
import hashlib

from database import get_database
from config import settings
from utils import get_current_timestamp
from whatsapp_integration import parse_order_from_whatsapp_message, send_payment_confirmation
from mpesa_integration import mpesa

router = APIRouter()

@router.post("/whatsapp")
async def whatsapp_webhook(
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Handle WhatsApp webhook events"""
    try:
        body = await request.body()
        data = json.loads(body)
        
        # Verify webhook signature (required in production)
        if settings.environment == "production" or settings.whatsapp_webhook_secret:
            signature = request.headers.get("X-Hub-Signature-256", "")
            if not verify_whatsapp_webhook(body, signature):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid webhook signature"
                )
        elif settings.environment == "development":
            # In development, log if signature is missing but don't fail
            signature = request.headers.get("X-Hub-Signature-256", "")
            if signature and not verify_whatsapp_webhook(body, signature):
                print("Warning: Invalid webhook signature in development mode")
        
        # Process webhook data
        if "entry" in data:
            for entry in data["entry"]:
                if "changes" in entry:
                    for change in entry["changes"]:
                        if change.get("field") == "messages":
                            await process_whatsapp_message(change["value"], db)
        
        return {"status": "ok"}
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"WhatsApp webhook error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error processing webhook"
        )

@router.get("/whatsapp")
async def verify_whatsapp_webhook(
    hub_mode: str = None,
    hub_challenge: str = None,
    hub_verify_token: str = None
):
    """Verify WhatsApp webhook"""
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        return int(hub_challenge)
    else:
        raise HTTPException(status_code=403, detail="Forbidden")

async def process_whatsapp_message(message_data: dict, db: AsyncIOMotorDatabase):
    """Process incoming WhatsApp message"""
    if "messages" not in message_data:
        return
    
    for message in message_data["messages"]:
        from_number = message["from"]
        message_body = message.get("text", {}).get("body", "")
        message_id = message["id"]
        
        # Parse order from message
        order_data = parse_order_from_whatsapp_message(message_body)
        if order_data:
            # Find business by WhatsApp number
            to_number = message_data.get("metadata", {}).get("phone_number_id")
            business = await db.businesses.find_one({"whatsapp_number": f"+{to_number}"})
            
            if business:
                # Create order automatically
                await create_order_from_whatsapp(
                    business_id=str(business["_id"]),
                    customer_phone=f"+{from_number}",
                    order_data=order_data,
                    message_id=message_id,
                    db=db
                )

def parse_order_from_message_legacy(message: str) -> dict:
    """Legacy function - use whatsapp_integration.parse_order_from_whatsapp_message instead"""
    # Simple parsing logic - enhance based on your message format
    # Expected format: "Order: Product1 x2, Product2 x1"
    
    if not message.lower().startswith("order:"):
        return None
    
    try:
        order_text = message[6:].strip()  # Remove "Order:" prefix
        items = []
        
        for item_text in order_text.split(","):
            item_text = item_text.strip()
            # Parse "Product Name x Quantity"
            if " x" in item_text:
                product_name, quantity_str = item_text.rsplit(" x", 1)
                quantity = int(quantity_str.strip())
                items.append({
                    "product_name": product_name.strip(),
                    "quantity": quantity
                })
        
        return {"items": items} if items else None
    
    except:
        return None

async def create_order_from_whatsapp(
    business_id: str,
    customer_phone: str,
    order_data: dict,
    message_id: str,
    db: AsyncIOMotorDatabase
):
    """Create order from WhatsApp message"""
    from services.order_service import create_order_logic
    from whatsapp_integration import send_order_confirmation, whatsapp
    
    try:
        # Create order using service
        # order_data["items"] contains [{"product_name": "...", "quantity": ...}]
        # create_order_logic will handle looking up products by name
        
        # We need a customer name. For WhatsApp, we might not have it if it's new.
        # process_whatsapp_message extracts contact_name but it's not passed here yet.
        # We might need to fetch it or default it.
        # For now let's default to "WhatsApp Customer" if we don't have better info
        # ideally we should pass it from process_whatsapp_message
        
        result = await create_order_logic(
            db=db,
            business_id=business_id,
            customer_phone=customer_phone,
            customer_name="WhatsApp Customer", # Placeholder, should be improved
            items=order_data["items"],
            whatsapp_message_id=message_id,
            notes=f"Order via WhatsApp (Message ID: {message_id})"
        )
        
        # Send confirmation
        await send_order_confirmation(
            customer_phone=result["customer_phone"],
            business_name=result["business_name"],
            order_number=result["order_number"],
            customer_name=result["customer_name"], # This will be what we passed in
            items=result["items"],
            total=result["total"],
            currency=result["currency"]
        )
        
    except Exception as e:
        print(f"Failed to create order from WhatsApp: {e}")
        # Log failure
        current_time = get_current_timestamp()
        webhook_log = {
            "type": "whatsapp_order_failed",
            "business_id": business_id,
            "customer_phone": customer_phone,
            "message_id": message_id,
            "order_data": order_data,
            "error": str(e),
            "created_at": current_time
        }
        await db.webhooks.insert_one(webhook_log)
        
        # Optionally send error message back to user
        try:
            await whatsapp.send_message(
                customer_phone, 
                "We received your order request but couldn't process it. Please check if product names are correct and try again, or visit our store link."
            )
        except:
            pass

@router.post("/mpesa")
async def mpesa_webhook(
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Handle M-Pesa webhook events"""
    try:
        body = await request.body()
        data = json.loads(body)
        
        # Verify M-Pesa webhook (if secret is configured)
        if settings.mpesa_webhook_secret:
            # M-Pesa doesn't use standard webhook signatures
            # Instead, validate the request comes from M-Pesa IP ranges
            # For now, we'll validate the structure
            if not validate_mpesa_webhook(data):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid M-Pesa webhook data"
                )
        
        # Process M-Pesa callback
        if "Body" in data and "stkCallback" in data["Body"]:
            callback_result = mpesa.validate_callback(data)
            
            if callback_result.get("checkout_request_id"):
                # Find payment by external reference
                payment = await db.payments.find_one({
                    "external_reference": callback_result["checkout_request_id"]
                })
                
                if payment:
                    current_time = get_current_timestamp()
                    
                    if callback_result["success"]:  # Payment successful
                        # Update payment status
                        await db.payments.update_one(
                            {"_id": payment["_id"]},
                            {
                                "$set": {
                                    "status": "completed",
                                    "updated_at": current_time,
                                    "external_reference": callback_result.get("mpesa_receipt_number")
                                }
                            }
                        )
                        
                        # Update order status
                        order = await db.orders.find_one({"_id": ObjectId(payment["order_id"])})
                        if order:
                            await db.orders.update_one(
                                {"_id": ObjectId(payment["order_id"])},
                                {"$set": {"status": "paid", "updated_at": current_time}}
                            )
                            
                            # Send payment confirmation via WhatsApp
                            business = await db.businesses.find_one({"_id": ObjectId(order["business_id"])})
                            if business:
                                await send_payment_confirmation(
                                    customer_phone=order["customer_phone"],
                                    business_name=business["name"],
                                    order_number=order["order_number"],
                                    customer_name=order["customer_name"],
                                    amount=payment["amount"],
                                    currency=business.get("currency", "KES"),
                                    mpesa_receipt=callback_result.get("mpesa_receipt_number")
                                )
                    
                    else:  # Payment failed
                        await db.payments.update_one(
                            {"_id": payment["_id"]},
                            {"$set": {"status": "failed", "updated_at": current_time}}
                        )
        
        return {"ResultCode": 0, "ResultDesc": "Success"}
    
    except Exception as e:
        print(f"M-Pesa webhook error: {e}")
        return {"ResultCode": 1, "ResultDesc": "Error"}

def verify_whatsapp_webhook(payload: bytes, signature: str) -> bool:
    """
    Verify WhatsApp webhook signature using HMAC SHA256
    
    Args:
        payload: Raw request body bytes
        signature: Signature from X-Hub-Signature-256 header
    
    Returns:
        True if signature is valid, False otherwise
    """
    if not signature:
        return False
    
    # Get webhook secret (prefer webhook_secret, fallback to token)
    webhook_secret = settings.whatsapp_webhook_secret or settings.whatsapp_token
    if not webhook_secret:
        # In development without credentials, allow if signature is not provided
        return signature == ""
    
    try:
        # Remove 'sha256=' prefix if present
        signature = signature.replace("sha256=", "").strip()
        
        # Calculate expected signature using HMAC SHA256
        expected_signature = hmac.new(
            webhook_secret.encode('utf-8'),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        # Use constant-time comparison to prevent timing attacks
        return hmac.compare_digest(signature, expected_signature)
    except Exception as e:
        print(f"Error verifying WhatsApp webhook signature: {e}")
        return False

def validate_mpesa_webhook(data: dict) -> bool:
    """
    Validate M-Pesa webhook data structure
    
    Args:
        data: Parsed webhook JSON data
    
    Returns:
        True if data structure is valid, False otherwise
    """
    try:
        # M-Pesa STK Push callback structure
        if "Body" not in data:
            return False
        
        body = data["Body"]
        if "stkCallback" not in body:
            return False
        
        stk_callback = body["stkCallback"]
        
        # Required fields
        required_fields = ["ResultCode", "ResultDesc", "MerchantRequestID", "CheckoutRequestID"]
        for field in required_fields:
            if field not in stk_callback:
                return False
        
        return True
    except Exception:
        return False