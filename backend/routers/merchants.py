from fastapi import APIRouter, HTTPException, status, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List
import re
import secrets
import string

from database import get_database
from models import BusinessCreate, Business
from auth import get_current_active_user
from config import settings
from utils import generate_store_slug, get_current_timestamp
from datetime import datetime, timedelta

async def get_advanced_analytics(business_id: str, db):
    """Get advanced analytics for the business"""
    try:
        # Date ranges
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)
        
        # Revenue trends
        revenue_pipeline = [
            {"$match": {"business_id": business_id, "status": "paid"}},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$created_at"}},
                "daily_revenue": {"$sum": "$total"},
                "orders_count": {"$sum": 1}
            }},
            {"$sort": {"_id": 1}},
            {"$limit": 30}
        ]
        
        revenue_trend = await db.orders.aggregate(revenue_pipeline).to_list(30)
        
        # Product performance
        product_pipeline = [
            {"$match": {"business_id": business_id}},
            {"$unwind": "$items"},
            {"$group": {
                "_id": "$items.product_name",
                "total_sold": {"$sum": "$items.quantity"},
                "total_revenue": {"$sum": "$items.total"},
                "orders_count": {"$sum": 1}
            }},
            {"$sort": {"total_revenue": -1}},
            {"$limit": 10}
        ]
        
        top_products = await db.orders.aggregate(product_pipeline).to_list(10)
        
        # Growth metrics
        this_week_orders = await db.orders.count_documents({
            "business_id": business_id,
            "created_at": {"$gte": week_ago}
        })
        
        last_week_orders = await db.orders.count_documents({
            "business_id": business_id,
            "created_at": {"$gte": week_ago - timedelta(days=7), "$lt": week_ago}
        })
        
        # Calculate growth rate
        growth_rate = 0
        if last_week_orders > 0:
            growth_rate = ((this_week_orders - last_week_orders) / last_week_orders) * 100
        
        # Average order value
        avg_order_pipeline = [
            {"$match": {"business_id": business_id, "status": {"$ne": "cancelled"}}},
            {"$group": {"_id": None, "avg_order_value": {"$avg": "$total"}}}
        ]
        
        avg_result = await db.orders.aggregate(avg_order_pipeline).to_list(1)
        avg_order_value = avg_result[0]["avg_order_value"] if avg_result else 0
        
        # Conversion insights
        total_customers = await db.customers.count_documents({"business_id": business_id})
        repeat_customers = await db.customers.count_documents({
            "business_id": business_id,
            "total_orders": {"$gt": 1}
        })
        
        repeat_rate = (repeat_customers / total_customers * 100) if total_customers > 0 else 0
        
        return {
            "revenue_trend": revenue_trend,
            "top_products": top_products,
            "growth_rate": round(growth_rate, 1),
            "avg_order_value": round(avg_order_value, 2),
            "repeat_customer_rate": round(repeat_rate, 1),
            "this_week_orders": this_week_orders,
            "last_week_orders": last_week_orders
        }
        
    except Exception as e:
        print(f"Analytics error: {e}")
        return {
            "revenue_trend": [],
            "top_products": [],
            "growth_rate": 0,
            "avg_order_value": 0,
            "repeat_customer_rate": 0,
            "this_week_orders": 0,
            "last_week_orders": 0
        }

router = APIRouter()

def generate_store_slug_legacy(business_name: str) -> str:
    """Legacy function - use utils.generate_store_slug instead"""
    # Convert to lowercase and replace spaces with hyphens
    slug = re.sub(r'[^a-zA-Z0-9\s]', '', business_name.lower())
    slug = re.sub(r'\s+', '-', slug.strip())
    
    # Add random suffix to ensure uniqueness
    random_suffix = ''.join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(4))
    return f"{slug}-{random_suffix}"

@router.post("/business", response_model=dict)
async def create_business(
    business_data: BusinessCreate,
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    # Check if user already has a business
    existing_business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if existing_business:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already has a business"
        )
    
    # Check if WhatsApp number is already used
    existing_whatsapp = await db.businesses.find_one({"whatsapp_number": business_data.whatsapp_number})
    if existing_whatsapp:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="WhatsApp number already registered"
        )
    
    # Generate unique store slug
    store_slug = generate_store_slug(business_data.name)
    
    # Ensure slug is unique
    while await db.businesses.find_one({"store_slug": store_slug}):
        store_slug = generate_store_slug(business_data.name)
    
    # Create business document
    current_time = get_current_timestamp()
    business_doc = {
        "owner_id": str(current_user["_id"]),
        "name": business_data.name,
        "whatsapp_number": business_data.whatsapp_number,
        "location": business_data.location,
        "currency": business_data.currency,
        "description": business_data.description,
        "category": business_data.category,
        "business_hours": business_data.business_hours,
        "welcome_message": business_data.welcome_message,
        "theme": business_data.theme,
        "store_slug": store_slug,
        "logo_url": None,
        "is_active": True,
        "subscription_tier": "free",
        "created_at": current_time,
        "updated_at": current_time
    }
    
    result = await db.businesses.insert_one(business_doc)
    
    return {
        "message": "Business created successfully",
        "business_id": str(result.inserted_id),
        "store_slug": store_slug,
        "store_url": f"{settings.app_url}/store.html?slug={store_slug}"
    }

@router.get("/business", response_model=dict)
async def get_my_business(
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    # Get business stats
    total_products = await db.products.count_documents({"business_id": str(business["_id"])})
    total_orders = await db.orders.count_documents({"business_id": str(business["_id"])})
    total_customers = await db.customers.count_documents({"business_id": str(business["_id"])})
    
    business_info = {
        "id": str(business["_id"]),
        "name": business["name"],
        "whatsapp_number": business["whatsapp_number"],
        "location": business["location"],
        "currency": business["currency"],
        "description": business.get("description"),
        "category": business.get("category"),
        "business_hours": business.get("business_hours"),
        "welcome_message": business.get("welcome_message"),
        "theme": business.get("theme", "green"),
        "store_slug": business["store_slug"],
        "store_url": f"{settings.app_url}/store.html?slug={business['store_slug']}",
        "logo_url": business.get("logo_url"),
        "subscription_tier": business["subscription_tier"],
        "stats": {
            "total_products": total_products,
            "total_orders": total_orders,
            "total_customers": total_customers
        },
        "created_at": business.get("created_at")
    }
    
    return business_info

@router.put("/business", response_model=dict)
async def update_business(
    business_data: dict,
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    # Update allowed fields
    update_data = {}
    allowed_fields = ["name", "location", "description", "logo_url", "category", "business_hours", "welcome_message", "theme"]
    
    for field in allowed_fields:
        if field in business_data:
            update_data[field] = business_data[field]
    
    if update_data:
        update_data["updated_at"] = get_current_timestamp()
        await db.businesses.update_one(
            {"_id": business["_id"]},
            {"$set": update_data}
        )
    
    return {"message": "Business updated successfully"}

@router.get("/dashboard", response_model=dict)
async def get_dashboard_data(
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    business_id = str(business["_id"])
    
    # Get recent orders
    recent_orders = await db.orders.find(
        {"business_id": business_id}
    ).sort("created_at", -1).limit(10).to_list(10)
    
    # Get order stats by status
    order_stats = {}
    statuses = ["pending", "confirmed", "paid", "delivered"]
    for status_val in statuses:
        count = await db.orders.count_documents({
            "business_id": business_id,
            "status": status_val
        })
        order_stats[status_val] = count
    
    # Get top customers
    top_customers = await db.customers.find(
        {"business_id": business_id}
    ).sort("total_spent", -1).limit(5).to_list(5)
    
    # Calculate total revenue (from paid orders)
    pipeline = [
        {"$match": {"business_id": business_id, "status": "paid"}},
        {"$group": {"_id": None, "total_revenue": {"$sum": "$total"}}}
    ]
    revenue_result = await db.orders.aggregate(pipeline).to_list(1)
    total_revenue = revenue_result[0]["total_revenue"] if revenue_result else 0
    
    # Get product statistics
    total_products = await db.products.count_documents({"business_id": business_id})
    active_products = await db.products.count_documents({
        "business_id": business_id, 
        "is_active": True
    })
    low_stock_products = await db.products.count_documents({
        "business_id": business_id,
        "$expr": {"$lte": ["$stock_quantity", "$low_stock_threshold"]}
    })
    
    # Get customer count
    total_customers = await db.customers.count_documents({"business_id": business_id})
    
    return {
        "business_name": business["name"],
        "total_revenue": total_revenue,
        "total_products": total_products,
        "active_products": active_products,
        "low_stock_products": low_stock_products,
        "total_customers": total_customers,
        "order_stats": order_stats,
        "recent_orders": [
            {
                "id": str(order["_id"]),
                "order_number": order["order_number"],
                "customer_name": order["customer_name"],
                "total": order["total"],
                "status": order["status"],
                "created_at": order.get("created_at")
            }
            for order in recent_orders
        ],
        "top_customers": [
            {
                "name": customer["name"],
                "phone_number": customer["phone_number"],
                "total_orders": customer["total_orders"],
                "total_spent": customer["total_spent"]
            }
            for customer in top_customers
        ],
        "analytics": await get_advanced_analytics(business_id, db)
    }