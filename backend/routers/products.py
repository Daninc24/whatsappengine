from fastapi import APIRouter, HTTPException, status, Depends, Query, File, UploadFile
from motor.motor_asyncio import AsyncIOMotorDatabase
from typing import List, Optional
from bson import ObjectId
import secrets
import string
import os
import uuid
from datetime import datetime, timedelta
from PIL import Image
import io

from database import get_database
from models import ProductCreate, Product, ProductUpdate, ProductBulkUpdate
from auth import get_current_active_user
from utils import get_current_timestamp, generate_sku, validate_product_data, get_stock_status

router = APIRouter()

@router.post("/", response_model=dict)
async def create_product(
    product_data: ProductCreate,
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Create a new product with advanced features"""
    # Get user's business
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    # Check subscription limits
    if business["subscription_tier"] == "free":
        product_count = await db.products.count_documents({"business_id": str(business["_id"])})
        if product_count >= 50:  # Increased limit
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Free tier allows maximum 50 products. Upgrade to add more."
            )
    
    # Validate and prepare product data
    product_dict = product_data.dict()
    product_dict = validate_product_data(product_dict)
    
    # Check for duplicate SKU
    if product_dict.get('sku'):
        existing_sku = await db.products.find_one({
            "business_id": str(business["_id"]),
            "sku": product_dict['sku']
        })
        if existing_sku:
            product_dict['sku'] = generate_sku()
    
    # Create product document
    current_time = get_current_timestamp()
    product_doc = {
        "business_id": str(business["_id"]),
        **product_dict,
        "is_active": True,
        "views_count": 0,
        "sales_count": 0,
        "rating": None,
        "review_count": 0,
        "created_at": current_time,
        "updated_at": current_time
    }
    
    result = await db.products.insert_one(product_doc)
    
    return {
        "message": "Product created successfully",
        "product_id": str(result.inserted_id),
        "sku": product_dict.get('sku')
    }

@router.post("/upload-image", response_model=dict)
async def upload_product_image(
    image: UploadFile = File(...),
    current_user: dict = Depends(get_current_active_user)
):
    """Upload product image and return URL"""
    # Validate file type
    allowed_types = ['image/jpeg', 'image/png', 'image/webp']
    if image.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only JPEG, PNG, and WebP images are allowed"
        )
    
    # Validate file size (max 5MB)
    max_size = 5 * 1024 * 1024  # 5MB
    contents = await image.read()
    if len(contents) > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size must be less than 5MB"
        )
    
    try:
        # Create uploads directory if it doesn't exist
        upload_dir = "uploads/products"
        os.makedirs(upload_dir, exist_ok=True)
        
        # Generate unique filename
        file_extension = image.filename.split('.')[-1].lower()
        unique_filename = f"{uuid.uuid4()}.{file_extension}"
        file_path = os.path.join(upload_dir, unique_filename)
        
        # Process and optimize image
        img = Image.open(io.BytesIO(contents))
        
        # Convert to RGB if necessary
        if img.mode in ('RGBA', 'LA', 'P'):
            img = img.convert('RGB')
        
        # Resize if too large (max 1200x1200)
        max_dimension = 1200
        if img.width > max_dimension or img.height > max_dimension:
            img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
        
        # Save optimized image
        img.save(file_path, 'JPEG', quality=85, optimize=True)
        
        # Return the URL
        image_url = f"/uploads/products/{unique_filename}"
        
        return {
            "message": "Image uploaded successfully",
            "image_url": image_url,
            "filename": unique_filename
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process image: {str(e)}"
        )

@router.get("/", response_model=dict)
async def get_products(
    category: Optional[str] = Query(None, description="Filter by category"),
    search: Optional[str] = Query(None, description="Search in name and description"),
    status: Optional[str] = Query(None, description="Filter by stock status: in_stock, low_stock, out_of_stock"),
    featured: Optional[bool] = Query(None, description="Filter featured products"),
    sort_by: Optional[str] = Query("created_at", description="Sort by: name, price, created_at, sales_count, views_count"),
    sort_order: Optional[str] = Query("desc", description="Sort order: asc, desc"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Get products with advanced filtering and pagination"""
    # Get user's business
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    # Build query
    query = {"business_id": str(business["_id"])}
    
    # Add filters
    if category:
        query["category"] = category
    
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"tags": {"$in": [search]}}
        ]
    
    if featured is not None:
        query["is_featured"] = featured
    
    # Stock status filter
    if status:
        if status == "out_of_stock":
            query["stock_quantity"] = 0
        elif status == "low_stock":
            query["$and"] = [
                {"stock_quantity": {"$gt": 0}},
                {"$expr": {"$lte": ["$stock_quantity", "$low_stock_threshold"]}}
            ]
        elif status == "in_stock":
            query["$expr"] = {"$gt": ["$stock_quantity", "$low_stock_threshold"]}
    
    # Calculate skip for pagination
    skip = (page - 1) * limit
    
    # Build sort
    sort_direction = 1 if sort_order == "asc" else -1
    sort_field = sort_by if sort_by in ["name", "price", "created_at", "sales_count", "views_count"] else "created_at"
    
    # Get products with pagination
    products = await db.products.find(query).sort(sort_field, sort_direction).skip(skip).limit(limit).to_list(limit)
    
    # Get total count for pagination
    total_count = await db.products.count_documents(query)
    
    # Format products
    formatted_products = []
    for product in products:
        stock_status = get_stock_status(product["stock_quantity"], product.get("low_stock_threshold", 5))
        
        formatted_product = {
            "id": str(product["_id"]),
            "name": product["name"],
            "price": product["price"],
            "description": product.get("description"),
            "image_url": product.get("image_url"),
            "stock_quantity": product["stock_quantity"],
            "category": product.get("category"),
            "sku": product.get("sku"),
            "weight": product.get("weight"),
            "dimensions": product.get("dimensions"),
            "tags": product.get("tags", []),
            "discount_price": product.get("discount_price"),
            "discount_percentage": product.get("discount_percentage"),
            "min_order_quantity": product.get("min_order_quantity", 1),
            "max_order_quantity": product.get("max_order_quantity"),
            "low_stock_threshold": product.get("low_stock_threshold", 5),
            "is_featured": product.get("is_featured", False),
            "is_active": product["is_active"],
            "views_count": product.get("views_count", 0),
            "sales_count": product.get("sales_count", 0),
            "rating": product.get("rating"),
            "review_count": product.get("review_count", 0),
            "stock_status": stock_status,
            "created_at": product.get("created_at"),
            "updated_at": product.get("updated_at")
        }
        formatted_products.append(formatted_product)
    
    return {
        "products": formatted_products,
        "pagination": {
            "page": page,
            "limit": limit,
            "total": total_count,
            "pages": (total_count + limit - 1) // limit
        },
        "filters": {
            "category": category,
            "search": search,
            "status": status,
            "featured": featured,
            "sort_by": sort_by,
            "sort_order": sort_order
        }
    }

@router.get("/analytics", response_model=dict)
async def get_product_analytics(
    days: int = Query(30, description="Number of days for analytics"),
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Get product analytics and insights"""
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    business_id = str(business["_id"])
    
    # Get product performance
    top_selling_pipeline = [
        {"$match": {"business_id": business_id}},
        {"$sort": {"sales_count": -1}},
        {"$limit": 10}
    ]
    
    top_selling = await db.products.aggregate(top_selling_pipeline).to_list(10)
    
    # Get low stock products
    low_stock_products = await db.products.find({
        "business_id": business_id,
        "$expr": {"$lte": ["$stock_quantity", "$low_stock_threshold"]},
        "stock_quantity": {"$gt": 0}
    }).to_list(20)
    
    # Get out of stock products
    out_of_stock_count = await db.products.count_documents({
        "business_id": business_id,
        "stock_quantity": 0
    })
    
    # Category distribution
    category_pipeline = [
        {"$match": {"business_id": business_id}},
        {"$group": {"_id": "$category", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    
    category_distribution = await db.products.aggregate(category_pipeline).to_list(20)
    
    # Price analysis
    price_pipeline = [
        {"$match": {"business_id": business_id}},
        {"$group": {
            "_id": None,
            "avg_price": {"$avg": "$price"},
            "min_price": {"$min": "$price"},
            "max_price": {"$max": "$price"},
            "total_products": {"$sum": 1}
        }}
    ]
    
    price_stats = await db.products.aggregate(price_pipeline).to_list(1)
    price_analysis = price_stats[0] if price_stats else {}
    
    return {
        "top_selling_products": [
            {
                "id": str(p["_id"]),
                "name": p["name"],
                "sales_count": p.get("sales_count", 0),
                "views_count": p.get("views_count", 0),
                "stock_quantity": p["stock_quantity"]
            }
            for p in top_selling
        ],
        "low_stock_products": [
            {
                "id": str(p["_id"]),
                "name": p["name"],
                "stock_quantity": p["stock_quantity"],
                "low_stock_threshold": p.get("low_stock_threshold", 5)
            }
            for p in low_stock_products
        ],
        "out_of_stock_count": out_of_stock_count,
        "category_distribution": [
            {"category": item["_id"] or "Uncategorized", "count": item["count"]}
            for item in category_distribution
        ],
        "price_analysis": {
            "average_price": round(price_analysis.get("avg_price", 0), 2),
            "min_price": price_analysis.get("min_price", 0),
            "max_price": price_analysis.get("max_price", 0),
            "total_products": price_analysis.get("total_products", 0)
        }
    }

@router.get("/categories", response_model=List[dict])
async def get_product_categories(
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Get all product categories with counts"""
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    pipeline = [
        {"$match": {"business_id": str(business["_id"])}},
        {"$group": {
            "_id": "$category",
            "count": {"$sum": 1},
            "active_count": {"$sum": {"$cond": ["$is_active", 1, 0]}}
        }},
        {"$sort": {"count": -1}}
    ]
    
    categories = await db.products.aggregate(pipeline).to_list(50)
    
    return [
        {
            "name": cat["_id"] or "Uncategorized",
            "count": cat["count"],
            "active_count": cat["active_count"]
        }
        for cat in categories
    ]

@router.put("/{product_id}", response_model=dict)
async def update_product(
    product_id: str,
    product_data: ProductUpdate,
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Update product with advanced features"""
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
    
    # Prepare update data
    update_data = {k: v for k, v in product_data.dict().items() if v is not None}
    
    if update_data:
        # Validate discount price if provided
        if 'discount_price' in update_data and 'price' not in update_data:
            current_price = product['price']
            if update_data['discount_price'] >= current_price:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Discount price must be less than regular price"
                )
        
        # Calculate discount percentage if discount price is provided
        if 'discount_price' in update_data:
            price = update_data.get('price', product['price'])
            discount_percentage = ((price - update_data['discount_price']) / price) * 100
            update_data['discount_percentage'] = round(discount_percentage, 2)
        
        update_data["updated_at"] = get_current_timestamp()
        
        await db.products.update_one(
            {"_id": ObjectId(product_id)},
            {"$set": update_data}
        )
    
    return {"message": "Product updated successfully"}

@router.post("/bulk-update", response_model=dict)
async def bulk_update_products(
    bulk_data: ProductBulkUpdate,
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Bulk update multiple products"""
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    # Validate product IDs
    try:
        object_ids = [ObjectId(pid) for pid in bulk_data.product_ids]
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid product IDs"
        )
    
    # Prepare update data
    update_data = {k: v for k, v in bulk_data.updates.dict().items() if v is not None}
    
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided"
        )
    
    update_data["updated_at"] = get_current_timestamp()
    
    # Perform bulk update
    result = await db.products.update_many(
        {
            "_id": {"$in": object_ids},
            "business_id": str(business["_id"])
        },
        {"$set": update_data}
    )
    
    return {
        "message": f"Updated {result.modified_count} products successfully",
        "updated_count": result.modified_count
    }

@router.post("/{product_id}/duplicate", response_model=dict)
async def duplicate_product(
    product_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Duplicate a product"""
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
    
    # Create duplicate
    current_time = get_current_timestamp()
    duplicate_product = product.copy()
    duplicate_product.pop("_id")
    duplicate_product["name"] = f"{product['name']} (Copy)"
    duplicate_product["sku"] = generate_sku()
    duplicate_product["created_at"] = current_time
    duplicate_product["updated_at"] = current_time
    duplicate_product["views_count"] = 0
    duplicate_product["sales_count"] = 0
    
    result = await db.products.insert_one(duplicate_product)
    
    return {
        "message": "Product duplicated successfully",
        "product_id": str(result.inserted_id),
        "sku": duplicate_product["sku"]
    }

@router.delete("/{product_id}", response_model=dict)
async def delete_product(
    product_id: str,
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Delete a product"""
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

@router.post("/bulk-delete", response_model=dict)
async def bulk_delete_products(
    product_ids: List[str],
    db: AsyncIOMotorDatabase = Depends(get_database),
    current_user: dict = Depends(get_current_active_user)
):
    """Bulk delete multiple products"""
    business = await db.businesses.find_one({"owner_id": str(current_user["_id"])})
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business not found"
        )
    
    try:
        object_ids = [ObjectId(pid) for pid in product_ids]
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid product IDs"
        )
    
    result = await db.products.delete_many({
        "_id": {"$in": object_ids},
        "business_id": str(business["_id"])
    })
    
    return {
        "message": f"Deleted {result.deleted_count} products successfully",
        "deleted_count": result.deleted_count
    }