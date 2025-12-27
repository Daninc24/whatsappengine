from fastapi import APIRouter, HTTPException, status, Depends, Query, File, UploadFile
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List, Optional
from bson import ObjectId
import secrets
import string
from datetime import datetime, timedelta

from database import get_database
from models import ProductCreate, Product, ProductUpdate, ProductBulkUpdate
from auth import get_current_active_user
from utils import get_current_timestamp, generate_sku

router = APIRouter()

@router.post("/", response_model=dict)
async def create_product(
    product_data: ProductCreate,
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
    
    # Check subscription limits for free tier
    if business["subscription_tier"] == "free":
        product_count = await db.products.count_documents({"business_id": str(business["_id"])})
        if product_count >= 10:  # Free tier limit
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Free tier allows maximum 10 products. Upgrade to add more."
            )
    
    # Create product document
    current_time = get_current_timestamp()
    product_doc = {
        "business_id": str(business["_id"]),
        "name": product_data.name,
        "price": product_data.price,
        "description": product_data.description,
        "image_url": product_data.image_url,
        "stock_quantity": product_data.stock_quantity,
        "category": product_data.category,
        "is_active": True,
        "created_at": current_time,
        "updated_at": current_time
    }
    
    result = await db.products.insert_one(product_doc)
    
    return {
        "message": "Product created successfully",
        "product_id": str(result.inserted_id)
    }

@router.get("/", response_model=List[dict])
async def get_my_products(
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
    
    products = await db.products.find(
        {"business_id": str(business["_id"])}
    ).sort("created_at", -1).to_list(100)
    
    return [
        {
            "id": str(product["_id"]),
            "name": product["name"],
            "price": product["price"],
            "description": product.get("description"),
            "image_url": product.get("image_url"),
            "stock_quantity": product["stock_quantity"],
            "category": product.get("category"),
            "is_active": product["is_active"],
            "created_at": product.get("created_at")
        }
        for product in products
    ]

@router.get("/{product_id}", response_model=dict)
async def get_product(
    product_id: str,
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
        product = await db.products.find_one({
            "_id": ObjectId(product_id),
            "business_id": str(business["_id"])
        })
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid product ID"
        )
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    return {
        "id": str(product["_id"]),
        "name": product["name"],
        "price": product["price"],
        "description": product.get("description"),
        "image_url": product.get("image_url"),
        "stock_quantity": product["stock_quantity"],
        "category": product.get("category"),
        "is_active": product["is_active"],
        "created_at": product.get("created_at")
    }

@router.put("/{product_id}", response_model=dict)
async def update_product(
    product_id: str,
    product_data: dict,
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
        product = await db.products.find_one({
            "_id": ObjectId(product_id),
            "business_id": str(business["_id"])
        })
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid product ID"
        )
    
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    # Update allowed fields
    update_data = {}
    allowed_fields = ["name", "price", "description", "image_url", "stock_quantity", "category", "is_active"]
    
    for field in allowed_fields:
        if field in product_data:
            update_data[field] = product_data[field]
    
    if update_data:
        update_data["updated_at"] = get_current_timestamp()
        await db.products.update_one(
            {"_id": ObjectId(product_id)},
            {"$set": update_data}
        )
    
    return {"message": "Product updated successfully"}

@router.delete("/{product_id}", response_model=dict)
async def delete_product(
    product_id: str,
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
        result = await db.products.delete_one({
            "_id": ObjectId(product_id),
            "business_id": str(business["_id"])
        })
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid product ID"
        )
    
    if result.deleted_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found"
        )
    
    return {"message": "Product deleted successfully"}