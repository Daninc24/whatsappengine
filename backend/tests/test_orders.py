import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId
from services.order_service import create_order_logic
from fastapi import HTTPException

@pytest.mark.asyncio
async def test_create_order_logic_success():
    # Mock DB
    db = AsyncMock()
    business_id = str(ObjectId())
    product_id = str(ObjectId())
    
    # Mock business
    db.businesses.find_one.return_value = {
        "_id": ObjectId(business_id),
        "name": "Test Business",
        "currency": "KES"
    }
    
    # Mock product
    db.products.find_one.return_value = {
        "_id": ObjectId(product_id),
        "name": "Test Product",
        "price": 100.0,
        "stock_quantity": 10,
        "is_active": True,
        "business_id": business_id
    }
    
    # Mock order check (no existing order with this number)
    db.orders.find_one.return_value = None
    
    # Mock insert
    db.orders.insert_one.return_value = MagicMock(inserted_id=ObjectId())
    
    # Execute
    items = [{"product_id": product_id, "quantity": 2}]
    result = await create_order_logic(
        db=db,
        business_id=business_id,
        customer_phone="+254700000000",
        customer_name="John Doe",
        items=items
    )
    
    # Verify
    assert result["total"] == 200.0
    assert result["items"][0]["quantity"] == 2
    assert result["items"][0]["total"] == 200.0
    
    # Verify DB calls
    assert db.orders.insert_one.called
    assert db.products.update_one.called # Stock update
    assert db.customers.insert_one.called or db.customers.update_one.called

@pytest.mark.asyncio
async def test_create_order_insufficient_stock():
    # Mock DB
    db = AsyncMock()
    business_id = str(ObjectId())
    product_id = str(ObjectId())
    
    # Mock business
    db.businesses.find_one.return_value = {"_id": ObjectId(business_id)}
    
    # Mock product with low stock
    db.products.find_one.return_value = {
        "_id": ObjectId(product_id),
        "name": "Test Product",
        "price": 100.0,
        "stock_quantity": 1,
        "is_active": True
    }
    
    # Execute
    items = [{"product_id": product_id, "quantity": 2}]
    
    with pytest.raises(HTTPException) as excinfo:
        await create_order_logic(
            db=db,
            business_id=business_id,
            customer_phone="+254700000000",
            customer_name="John Doe",
            items=items
        )
    
    assert excinfo.value.status_code == 400
    assert "Insufficient stock" in excinfo.value.detail
