"""
Performance optimization utilities
"""
from functools import lru_cache
from typing import Dict, List, Any, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
import asyncio
from datetime import datetime, timedelta

# Cache for frequently accessed data
_cache: Dict[str, Any] = {}
_cache_timestamps: Dict[str, datetime] = {}
CACHE_TTL = 300  # 5 minutes default TTL


def get_cached(key: str, ttl: int = CACHE_TTL) -> Optional[Any]:
    """
    Get value from cache if not expired
    
    Args:
        key: Cache key
        ttl: Time to live in seconds
    
    Returns:
        Cached value or None if expired/not found
    """
    if key not in _cache:
        return None
    
    # Check if expired
    if key in _cache_timestamps:
        age = (datetime.utcnow() - _cache_timestamps[key]).total_seconds()
        if age > ttl:
            # Expired, remove from cache
            _cache.pop(key, None)
            _cache_timestamps.pop(key, None)
            return None
    
    return _cache.get(key)


def set_cached(key: str, value: Any) -> None:
    """
    Set value in cache with current timestamp
    
    Args:
        key: Cache key
        value: Value to cache
    """
    _cache[key] = value
    _cache_timestamps[key] = datetime.utcnow()


def clear_cache(pattern: Optional[str] = None) -> None:
    """
    Clear cache entries
    
    Args:
        pattern: Optional pattern to match keys (if None, clears all)
    """
    if pattern:
        keys_to_remove = [k for k in _cache.keys() if pattern in k]
        for key in keys_to_remove:
            _cache.pop(key, None)
            _cache_timestamps.pop(key, None)
    else:
        _cache.clear()
        _cache_timestamps.clear()


async def batch_fetch_products(
    db: AsyncIOMotorDatabase,
    product_ids: List[str],
    business_id: str
) -> Dict[str, Dict]:
    """
    Batch fetch products to reduce database queries
    
    Args:
        db: Database connection
        product_ids: List of product IDs to fetch
        business_id: Business ID for filtering
    
    Returns:
        Dictionary mapping product_id to product data
    """
    # Convert to ObjectIds
    object_ids = [ObjectId(pid) for pid in product_ids if ObjectId.is_valid(pid)]
    
    if not object_ids:
        return {}
    
    # Fetch all products in one query
    cursor = db.products.find({
        "_id": {"$in": object_ids},
        "business_id": business_id,
        "is_active": True
    })
    
    products = await cursor.to_list(length=len(object_ids))
    
    # Return as dictionary
    return {str(p["_id"]): p for p in products}


async def optimize_order_creation(
    db: AsyncIOMotorDatabase,
    order_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Optimize order creation by batching operations
    
    Args:
        db: Database connection
        order_data: Order data dictionary
    
    Returns:
        Created order data
    """
    # Extract product IDs
    product_ids = [item.get("product_id") for item in order_data.get("items", [])]
    
    # Batch fetch products
    business_id = order_data.get("business_id")
    products = await batch_fetch_products(db, product_ids, business_id)
    
    # Validate all products exist and are available
    validated_items = []
    for item in order_data.get("items", []):
        product_id = item.get("product_id")
        if product_id not in products:
            raise ValueError(f"Product {product_id} not found")
        
        product = products[product_id]
        quantity = item.get("quantity", 1)
        
        if product.get("stock_quantity", 0) < quantity:
            raise ValueError(f"Insufficient stock for {product.get('name')}")
        
        validated_items.append({
            **item,
            "product_name": product.get("name"),
            "price": product.get("price")
        })
    
    # Update order data with validated items
    order_data["items"] = validated_items
    
    return order_data


def create_indexes_async(db: AsyncIOMotorDatabase) -> None:
    """
    Create database indexes for performance optimization
    
    This should be called during application startup
    """
    # Note: This is a placeholder - actual index creation should be done
    # in database.py or a migration script
    pass


class QueryOptimizer:
    """Helper class for optimizing database queries"""
    
    @staticmethod
    async def paginate_query(
        cursor,
        page: int = 1,
        page_size: int = 20,
        max_page_size: int = 100
    ) -> Dict[str, Any]:
        """
        Optimize pagination queries
        
        Args:
            cursor: MongoDB cursor
            page: Page number (1-indexed)
            page_size: Items per page
            max_page_size: Maximum allowed page size
        
        Returns:
            Dictionary with data, total, page, page_size
        """
        # Limit page size
        page_size = min(page_size, max_page_size)
        page = max(1, page)
        
        # Calculate skip
        skip = (page - 1) * page_size
        
        # Get total count (if needed)
        # Note: count() can be expensive, consider caching
        total = await cursor.count()
        
        # Apply pagination
        cursor.skip(skip).limit(page_size)
        
        # Fetch data
        data = await cursor.to_list(length=page_size)
        
        return {
            "data": data,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size
        }
    
    @staticmethod
    def build_optimized_query(
        filters: Dict[str, Any],
        search_term: Optional[str] = None,
        sort_by: Optional[str] = None,
        sort_order: int = -1
    ) -> Dict[str, Any]:
        """
        Build optimized MongoDB query
        
        Args:
            filters: Base filters
            search_term: Optional search term
            sort_by: Field to sort by
            sort_order: Sort order (1 for ascending, -1 for descending)
        
        Returns:
            Optimized query dictionary
        """
        query = filters.copy()
        
        # Add text search if provided
        if search_term:
            query["$or"] = [
                {"name": {"$regex": search_term, "$options": "i"}},
                {"description": {"$regex": search_term, "$options": "i"}}
            ]
        
        # Add sort
        sort_dict = {}
        if sort_by:
            sort_dict[sort_by] = sort_order
        
        return {"query": query, "sort": sort_dict}

