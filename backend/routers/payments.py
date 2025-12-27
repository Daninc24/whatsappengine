from fastapi import APIRouter, HTTPException, status, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
import httpx
import base64
import secrets
import string
from datetime import datetime

from database import get_database
from models import PaymentCreate, PaymentMethod, PaymentStatus
from config import settings
from utils import generate_transaction_id, get_current_timestamp
from invoice_generator import invoice_generator
from mpesa_integration import simulate_mpesa_stk_push

router = APIRouter()

def generate_transaction_id() -> str:
    """Generate unique transaction ID"""
    return ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(12))

@router.post("/mpesa/stk-push", response_model=dict)
async def initiate_mpesa_payment(
    payment_data: PaymentCreate,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    # Verify order exists
    try:
        order = await db.orders.find_one({"_id": ObjectId(payment_data.order_id)})
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid order ID"
        )
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    if order["status"] == "paid":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order already paid"
        )
    
    # Generate transaction ID
    transaction_id = generate_transaction_id()
    
    # Create payment record
    current_time = get_current_timestamp()
    payment_doc = {
        "order_id": payment_data.order_id,
        "transaction_id": transaction_id,
        "amount": payment_data.amount,
        "method": "mpesa",
        "status": "pending",
        "phone_number": payment_data.phone_number,
        "external_reference": None,
        "created_at": current_time,
        "updated_at": current_time
    }
    
    payment_result = await db.payments.insert_one(payment_doc)
    
    # Initiate M-Pesa STK Push (real or simulated)
    mpesa_response = await simulate_mpesa_stk_push(
        phone_number=payment_data.phone_number,
        amount=payment_data.amount,
        transaction_id=transaction_id
    )
    
    if mpesa_response.get("success"):
        # Update payment with external reference
        await db.payments.update_one(
            {"_id": payment_result.inserted_id},
            {"$set": {"external_reference": mpesa_response.get("checkout_request_id")}}
        )
        
        return {
            "message": "STK push initiated successfully",
            "payment_id": str(payment_result.inserted_id),
            "transaction_id": transaction_id,
            "checkout_request_id": mpesa_response.get("checkout_request_id")
        }
    else:
        # Update payment status to failed
        await db.payments.update_one(
            {"_id": payment_result.inserted_id},
            {"$set": {"status": "failed"}}
        )
        
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to initiate M-Pesa payment"
        )

async def simulate_mpesa_stk_push(phone_number: str, amount: float, transaction_id: str) -> dict:
    """Simulate M-Pesa STK Push - Replace with actual M-Pesa integration"""
    # In production, implement actual M-Pesa STK Push API call
    # This is a simulation for development
    
    return {
        "success": True,
        "checkout_request_id": f"ws_CO_{transaction_id}",
        "response_code": "0",
        "response_description": "Success. Request accepted for processing"
    }

@router.post("/card", response_model=dict)
async def initiate_card_payment(
    payment_data: PaymentCreate,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    # Verify order exists
    try:
        order = await db.orders.find_one({"_id": ObjectId(payment_data.order_id)})
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid order ID"
        )
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    if order["status"] == "paid":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order already paid"
        )
    
    # Generate transaction ID
    transaction_id = generate_transaction_id()
    
    # Create payment record
    current_time = get_current_timestamp()
    payment_doc = {
        "order_id": payment_data.order_id,
        "transaction_id": transaction_id,
        "amount": payment_data.amount,
        "method": "card",
        "status": "pending",
        "phone_number": None,
        "external_reference": None,
        "created_at": current_time,
        "updated_at": current_time
    }
    
    payment_result = await db.payments.insert_one(payment_doc)
    
    # In production, integrate with Stripe or other card processor
    # For now, return payment intent details
    
    return {
        "message": "Card payment initiated",
        "payment_id": str(payment_result.inserted_id),
        "transaction_id": transaction_id,
        "payment_url": f"{settings.app_url}/payment/{transaction_id}"
    }

@router.get("/{payment_id}/status", response_model=dict)
async def get_payment_status(
    payment_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    try:
        payment = await db.payments.find_one({"_id": ObjectId(payment_id)})
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid payment ID"
        )
    
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found"
        )
    
    return {
        "payment_id": str(payment["_id"]),
        "transaction_id": payment["transaction_id"],
        "status": payment["status"],
        "amount": payment["amount"],
        "method": payment["method"],
        "created_at": payment.get("created_at")
    }

@router.post("/confirm/{transaction_id}", response_model=dict)
async def confirm_payment(
    transaction_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Manually confirm payment - for testing purposes"""
    payment = await db.payments.find_one({"transaction_id": transaction_id})
    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found"
        )
    
    if payment["status"] == "completed":
        return {"message": "Payment already confirmed"}
    
    # Update payment status
    current_time = get_current_timestamp()
    await db.payments.update_one(
        {"_id": payment["_id"]},
        {
            "$set": {
                "status": "completed",
                "updated_at": current_time
            }
        }
    )
    
    # Update order status
    await db.orders.update_one(
        {"_id": ObjectId(payment["order_id"])},
        {
            "$set": {
                "status": "paid",
                "updated_at": current_time
            }
        }
    )
    
    # Generate invoice
    try:
        order = await db.orders.find_one({"_id": ObjectId(payment["order_id"])})
        business = await db.businesses.find_one({"_id": ObjectId(order["business_id"])})
        
        if order and business:
            # Add invoice number to order
            invoice_number = f"INV-{datetime.utcnow().strftime('%Y%m%d')}-{transaction_id[:6]}"
            await db.orders.update_one(
                {"_id": ObjectId(payment["order_id"])},
                {"$set": {"invoice_number": invoice_number}}
            )
            
            # Generate PDF invoice (optional - can be generated on demand)
            # invoice_pdf = invoice_generator.generate_invoice_base64(order, business)
            
    except Exception as e:
        print(f"Invoice generation error: {e}")
        # Don't fail the payment confirmation if invoice generation fails
    
    return {"message": "Payment confirmed successfully"}

@router.get("/invoice/{order_id}", response_model=dict)
async def generate_invoice(
    order_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Generate invoice PDF for an order"""
    try:
        order = await db.orders.find_one({"_id": ObjectId(order_id)})
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid order ID"
        )
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    # Get business information
    business = await db.businesses.find_one({"_id": ObjectId(order["business_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    try:
        # Generate invoice PDF as base64
        invoice_base64 = invoice_generator.generate_invoice_base64(order, business)
        
        return {
            "order_id": order_id,
            "invoice_number": order.get("invoice_number", "N/A"),
            "invoice_pdf": invoice_base64,
            "content_type": "application/pdf"
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate invoice: {str(e)}"
        )