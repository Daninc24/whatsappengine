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
        
        # Verify webhook (in production, verify signature)
        if not verify_whatsapp_webhook(body, request.headers.get("X-Hub-Signature-256", "")):
            raise HTTPException(status_code=401, detail="Invalid signature")
        
        # Process webhook data
        if "entry" in data:
            for entry in data["entry"]:
                if "changes" in entry:
                    for change in entry["changes"]:
                        if change.get("field") == "messages":
                            await process_whatsapp_message(change["value"], db)
        
        return {"status": "ok"}
    
    except Exception as e:
        print(f"WhatsApp webhook error: {e}")
        return {"status": "error", "message": str(e)}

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
    # This is a simplified version - enhance based on your needs
    # You would need to match product names to actual products
    # and handle customer information
    
    # For now, just log the order attempt
    current_time = get_current_timestamp()
    webhook_log = {
        "type": "whatsapp_order",
        "business_id": business_id,
        "customer_phone": customer_phone,
        "message_id": message_id,
        "order_data": order_data,
        "processed": False,
        "created_at": current_time
    }
    
    await db.webhooks.insert_one(webhook_log)

@router.post("/mpesa")
async def mpesa_webhook(
    request: Request,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Handle M-Pesa webhook events"""
    try:
        body = await request.body()
        data = json.loads(body)
        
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
    """Verify WhatsApp webhook signature"""
    if not signature:
        return False
    
    try:
        # Remove 'sha256=' prefix
        signature = signature.replace("sha256=", "")
        
        # Calculate expected signature
        expected_signature = hmac.new(
            settings.whatsapp_token.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(signature, expected_signature)
    except:
        return False