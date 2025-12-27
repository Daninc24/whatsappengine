from fastapi import APIRouter, HTTPException, status, Depends
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List
from bson import ObjectId

from database import get_database
from models import StorePublic

router = APIRouter()

@router.get("/{store_slug}", response_model=dict)
async def get_public_store(
    store_slug: str,
    category: str = None,
    search: str = None,
    min_price: float = None,
    max_price: float = None,
    db: AsyncIOMotorDatabase = Depends(get_database)
):
    """Get public store information and products with filtering"""
    
    # Find business by store slug
    business = await db.businesses.find_one({
        "store_slug": store_slug,
        "is_active": True
    })
    
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Store not found"
        )
    
    # Build product query with filters
    product_query = {
        "business_id": str(business["_id"]),
        "is_active": True
    }
    
    # Add category filter
    if category:
        product_query["category"] = category
    
    # Add price range filter
    if min_price is not None or max_price is not None:
        price_filter = {}
        if min_price is not None:
            price_filter["$gte"] = min_price
        if max_price is not None:
            price_filter["$lte"] = max_price
        product_query["price"] = price_filter
    
    # Add search filter
    if search:
        product_query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}}
        ]
    
    # Get filtered products
    products = await db.products.find(product_query).to_list(100)
    
    # Format products for public view
    formatted_products = [
        {
            "id": str(product["_id"]),
            "name": product["name"],
            "price": product["price"],
            "description": product.get("description"),
            "image_url": product.get("image_url"),
            "stock_quantity": product["stock_quantity"],
            "category": product.get("category"),
            "is_active": product["is_active"]
        }
        for product in products
    ]
    
    # Get all categories for filter options
    all_categories = await db.products.distinct("category", {
        "business_id": str(business["_id"]),
        "is_active": True,
        "category": {"$ne": None}
    })
    
    # Return enhanced store data
    return {
        "business_name": business["name"],
        "description": business.get("description"),
        "logo_url": business.get("logo_url"),
        "whatsapp_number": business["whatsapp_number"],
        "location": business["location"],
        "currency": business["currency"],
        "category": business.get("category"),
        "business_hours": business.get("business_hours"),
        "welcome_message": business.get("welcome_message"),
        "theme": business.get("theme", "green"),
        "products": formatted_products,
        "store_stats": {
            "total_products": len(formatted_products),
            "all_categories": all_categories,
            "filtered_count": len(formatted_products),
            "price_range": {
                "min": min([p["price"] for p in formatted_products]) if formatted_products else 0,
                "max": max([p["price"] for p in formatted_products]) if formatted_products else 0
            }
        },
        "filters": {
            "category": category,
            "search": search,
            "min_price": min_price,
            "max_price": max_price
        }
    }