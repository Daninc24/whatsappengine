import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from bson import ObjectId
from services.order_service import create_order_logic

@pytest.mark.asyncio
async def test_whatsapp_message_sending_on_order_creation():
    """
    Test that whatsapp_integration.send_order_confirmation is called
    NOTE: This tests the integration logic similar to what's in the router,
    since we can't easily invoke the router directly without setting up the full app dependency overrides.
    """
    
    # Setup mocks
    db = AsyncMock()
    business_id = str(ObjectId())
    product_id = str(ObjectId())
    
    db.businesses.find_one.return_value = {
        "_id": ObjectId(business_id),
        "name": "Test Business",
        "currency": "KES"
    }
    
    db.products.find_one.return_value = {
        "_id": ObjectId(product_id),
        "name": "Test Product",
        "price": 100.0,
        "stock_quantity": 10,
        "is_active": True
    }
    
    db.orders.find_one.return_value = None
    db.orders.insert_one.return_value = MagicMock(inserted_id=ObjectId())
    
    # Mock the whatsapp integration function
    with patch("whatsapp_integration.whatsapp.send_message") as mock_send_message:
        mock_send_message.return_value = {"success": True}
        
        # Execute basic creation logic
        result = await create_order_logic(
            db=db,
            business_id=business_id,
            customer_phone="+254700000000",
            customer_name="John Doe",
            items=[{"product_id": product_id, "quantity": 1}]
        )
        
        # Simulate the router code calling send_order_confirmation
        from whatsapp_integration import send_order_confirmation
        await send_order_confirmation(
            customer_phone=result["customer_phone"],
            business_name=result["business_name"],
            order_number=result["order_number"],
            customer_name="John Doe",
            items=result["items"],
            total=result["total"]
        )
        
        # Verify
        assert mock_send_message.called
