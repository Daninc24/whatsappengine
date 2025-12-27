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
    # Verify business exists
    business = await db.businesses.find_one({"_id": ObjectId(business_id)})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    # Validate products and calculate totals
    total_amount = 0
    validated_items = []
    
    for item in order_data.items:
        product = await db.products.find_one({"_id": ObjectId(item.product_id)})
        if not product or not product["is_active"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product {item.product_name} not available"
            )
        
        if product["stock_quantity"] < item.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock for {item.product_name}"
            )
        
        item_total = product["price"] * item.quantity
        total_amount += item_total
        
        validated_items.append({
            "product_id": str(product["_id"]),
            "product_name": product["name"],
            "price": product["price"],
            "quantity": item.quantity,
            "total": item_total
        })
    
    # Generate unique order number
    order_number = generate_order_number()
    while await db.orders.find_one({"order_number": order_number}):
        order_number = generate_order_number()
    
    # Create order document
    current_time = get_current_timestamp()
    order_doc = {
        "business_id": business_id,
        "order_number": order_number,
        "customer_phone": order_data.customer_phone,
        "customer_name": order_data.customer_name,
        "items": validated_items,
        "subtotal": total_amount,
        "tax": 0.0,  # Add tax calculation if needed
        "total": total_amount,
        "status": "pending",
        "delivery_address": order_data.delivery_address,
        "notes": order_data.notes,
        "whatsapp_message_id": None,
        "created_at": current_time,
        "updated_at": current_time
    }
    
    result = await db.orders.insert_one(order_doc)
    
    # Update product stock
    for item in validated_items:
        await db.products.update_one(
            {"_id": ObjectId(item["product_id"])},
            {"$inc": {"stock_quantity": -item["quantity"]}}
        )
    
    # Update or create customer record
    await update_customer_record(db, business_id, order_data.customer_phone, order_data.customer_name, total_amount)
    
    return {
        "message": "Order created successfully",
        "order_id": str(result.inserted_id),
        "order_number": order_number,
        "total": total_amount
    }

async def update_customer_record(db, business_id: str, phone: str, name: str, order_amount: float):
    """Update customer statistics"""
    current_time = get_current_timestamp()
    customer = await db.customers.find_one({
        "business_id": business_id,
        "phone_number": phone
    })
    
    if customer:
        await db.customers.update_one(
            {"_id": customer["_id"]},
            {
                "$inc": {
                    "total_orders": 1,
                    "total_spent": order_amount
                },
                "$set": {
                    "name": name,  # Update name in case it changed
                    "last_order_date": current_time,
                    "updated_at": current_time
                }
            }
        )
    else:
        customer_doc = {
            "business_id": business_id,
            "phone_number": phone,
            "name": name,
            "total_orders": 1,
            "total_spent": order_amount,
            "last_order_date": current_time,
            "created_at": current_time,
            "updated_at": current_time
        }
        await db.customers.insert_one(customer_doc)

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