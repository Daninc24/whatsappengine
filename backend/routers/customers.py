from fastapi import APIRouter, HTTPException, status, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List
from bson import ObjectId

from database import get_database
from auth import get_current_active_user
from utils import get_current_timestamp, mask_phone_number

router = APIRouter()

@router.get("/", response_model=List[dict])
async def get_my_customers(
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Get all customers for the merchant's business"""
    # Get user's business
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    customers = await db.customers.find(
        {"business_id": str(business["_id"])}
    ).sort("total_spent", -1).to_list(100)
    
    return [
        {
            "id": str(customer["_id"]),
            "name": customer["name"],
            "phone_number": customer["phone_number"],
            "phone_masked": mask_phone_number(customer["phone_number"]),
            "total_orders": customer["total_orders"],
            "total_spent": customer["total_spent"],
            "last_order_date": customer.get("last_order_date"),
            "created_at": customer.get("created_at")
        }
        for customer in customers
    ]

@router.get("/{customer_id}", response_model=dict)
async def get_customer(
    customer_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Get specific customer details"""
    # Get user's business
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    try:
        customer = await db.customers.find_one({
            "_id": ObjectId(customer_id),
            "business_id": str(business["_id"])
        })
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid customer ID"
        )
    
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )
    
    # Get customer's orders
    orders = await db.orders.find(
        {
            "business_id": str(business["_id"]),
            "customer_phone": customer["phone_number"]
        }
    ).sort("created_at", -1).limit(10).to_list(10)
    
    return {
        "id": str(customer["_id"]),
        "name": customer["name"],
        "phone_number": customer["phone_number"],
        "total_orders": customer["total_orders"],
        "total_spent": customer["total_spent"],
        "last_order_date": customer.get("last_order_date"),
        "created_at": customer.get("created_at"),
        "recent_orders": [
            {
                "id": str(order["_id"]),
                "order_number": order["order_number"],
                "total": order["total"],
                "status": order["status"],
                "created_at": order.get("created_at")
            }
            for order in orders
        ]
    }

@router.put("/{customer_id}/notes", response_model=dict)
async def update_customer_notes(
    customer_id: str,
    notes_data: dict,
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Update customer notes"""
    # Get user's business
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    try:
        result = await db.customers.update_one(
            {
                "_id": ObjectId(customer_id),
                "business_id": str(business["_id"])
            },
            {
                "$set": {
                    "notes": notes_data.get("notes", ""),
                    "updated_at": get_current_timestamp()
                }
            }
        )
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid customer ID"
        )
    
    if result.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found"
        )
    
    return {"message": "Customer notes updated successfully"}

@router.get("/stats/overview", response_model=dict)
async def get_customer_stats(
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Get customer statistics overview"""
    # Get user's business
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    business_id = str(business["_id"])
    
    # Total customers
    total_customers = await db.customers.count_documents({"business_id": business_id})
    
    # New customers this month
    from datetime import datetime, timedelta
    current_month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    new_customers_this_month = await db.customers.count_documents({
        "business_id": business_id,
        "created_at": {"$gte": current_month_start}
    })
    
    # Top spending customers
    top_customers = await db.customers.find(
        {"business_id": business_id}
    ).sort("total_spent", -1).limit(5).to_list(5)
    
    # Customer lifetime value average
    pipeline = [
        {"$match": {"business_id": business_id}},
        {"$group": {"_id": None, "avg_ltv": {"$avg": "$total_spent"}}}
    ]
    ltv_result = await db.customers.aggregate(pipeline).to_list(1)
    avg_ltv = ltv_result[0]["avg_ltv"] if ltv_result else 0
    
    # Repeat customers (more than 1 order)
    repeat_customers = await db.customers.count_documents({
        "business_id": business_id,
        "total_orders": {"$gt": 1}
    })
    
    return {
        "total_customers": total_customers,
        "new_customers_this_month": new_customers_this_month,
        "repeat_customers": repeat_customers,
        "repeat_customer_rate": (repeat_customers / total_customers * 100) if total_customers > 0 else 0,
        "average_lifetime_value": avg_ltv,
        "top_customers": [
            {
                "name": customer["name"],
                "phone_masked": mask_phone_number(customer["phone_number"]),
                "total_spent": customer["total_spent"],
                "total_orders": customer["total_orders"]
            }
            for customer in top_customers
        ]
    }