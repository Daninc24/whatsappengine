from fastapi import APIRouter, HTTPException, status, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List
from bson import ObjectId
import secrets
import string

from database import get_database
from models import OrderCreate, Order, OrderStatus
from auth import get_current_active_user
from utils import generate_order_number, get_current_timestamp

router = APIRouter()

def generate_order_number_legacy() -> str:
    """Legacy function - use utils.generate_order_number instead"""
    return ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))

@router.post("/", response_model=dict)
async def create_order(
    order_data: OrderCreate,
    business_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    from services.order_service import create_order_logic
    from whatsapp_integration import send_order_confirmation
    
    # Convert items model to dict list
    items_list = [{"product_id": item.product_id, "quantity": item.quantity, "product_name": item.product_name} 
                  for item in order_data.items]
    
    # Create order using service
    result = await create_order_logic(
        db=db,
        business_id=business_id,
        customer_phone=order_data.customer_phone,
        customer_name=order_data.customer_name,
        items=items_list,
        delivery_address=order_data.delivery_address,
        notes=order_data.notes
    )
    
    # Send WhatsApp confirmation
    # We run this in background or just await it but catch errors so we don't fail the API request
    try:
        await send_order_confirmation(
            customer_phone=result["customer_phone"],
            business_name=result["business_name"],
            order_number=result["order_number"],
            customer_name=order_data.customer_name,
            items=result["items"],
            total=result["total"],
            currency=result["currency"]
        )
    except Exception as e:
        print(f"Failed to send WhatsApp confirmation: {e}")
        # Don't raise exception, order is already created
    
    return {
        "message": "Order created successfully",
        "order_id": result["order_id"],
        "order_number": result["order_number"],
        "total": result["total"]
    }

@router.get("/", response_model=List[dict])
async def get_my_orders(
    status_filter: str = None,
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    # Get user's business
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    # Build query
    query = {"business_id": str(business["_id"])}
    if status_filter:
        query["status"] = status_filter
    
    orders = await db.orders.find(query).sort("created_at", -1).to_list(100)
    
    return [
        {
            "id": str(order["_id"]),
            "order_number": order["order_number"],
            "customer_name": order["customer_name"],
            "customer_phone": order["customer_phone"],
            "items": order["items"],
            "total": order["total"],
            "status": order["status"],
            "delivery_address": order.get("delivery_address"),
            "notes": order.get("notes"),
            "created_at": order.get("created_at")
        }
        for order in orders
    ]

@router.get("/{order_id}", response_model=dict)
async def get_order(
    order_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    # Get user's business
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    try:
        order = await db.orders.find_one({
            "_id": ObjectId(order_id),
            "business_id": str(business["_id"])
        })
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
    
    return {
        "id": str(order["_id"]),
        "order_number": order["order_number"],
        "customer_name": order["customer_name"],
        "customer_phone": order["customer_phone"],
        "items": order["items"],
        "subtotal": order["subtotal"],
        "tax": order["tax"],
        "total": order["total"],
        "status": order["status"],
        "delivery_address": order.get("delivery_address"),
        "notes": order.get("notes"),
        "created_at": order.get("created_at")
    }

@router.put("/{order_id}/status", response_model=dict)
async def update_order_status(
    order_id: str,
    new_status: OrderStatus,
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    # Get user's business
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    try:
        result = await db.orders.update_one(
            {
                "_id": ObjectId(order_id),
                "business_id": str(business["_id"])
            },
            {
                "$set": {
                    "status": new_status.value,
                    "updated_at": get_current_timestamp()
                }
            }
        )
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid order ID"
        )
    
    if result.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    return {"message": f"Order status updated to {new_status.value}"}