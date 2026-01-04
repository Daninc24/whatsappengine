from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
from fastapi import HTTPException, status
from typing import List, Dict, Optional, Any
from utils import generate_order_number, get_current_timestamp

async def create_order_logic(
    db: AsyncIOMotorDatabase,
    business_id: str,
    customer_phone: str,
    customer_name: str,
    items: List[Dict[str, Any]],
    delivery_address: Optional[str] = None,
    notes: Optional[str] = None,
    whatsapp_message_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    Centralized logic for creating an order.
    
    Args:
        db: Database connection
        business_id: The ID of the business
        customer_phone: Customer's phone number
        customer_name: Customer's name
        items: List of items with 'product_id' (or we find by name later) and 'quantity'
        delivery_address: Optional delivery address
        notes: Optional notes
        whatsapp_message_id: Optional WhatsApp message ID if from webhook
        
    Returns:
        Dict with created order details
    """
    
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
    
    for item in items:
        # Check if we have product_id or need to find by name
        product = None
        if "product_id" in item:
            try:
                product = await db.products.find_one({"_id": ObjectId(item["product_id"])})
            except:
                pass # Invalid ID format
        elif "product_name" in item:
            # Case insensitive search for product name within this business
            # This is useful for WhatsApp orders
            product = await db.products.find_one({
                "business_id": business_id, 
                "name": {"$regex": f"^{item['product_name']}$", "$options": "i"}
            })
            
        if not product or not product.get("is_active", True):
            # For API orders we want strict validation
            # For WhatsApp we might want to be more lenient or handle differently, 
            # but for now we enforce existence
            error_detail = f"Product {item.get('product_name', 'unknown')} not available"
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_detail
            )
        
        # Check stock
        requested_qty = item.get("quantity", 1)
        if product["stock_quantity"] < requested_qty:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock for {product['name']}"
            )
        
        item_total = product["price"] * requested_qty
        total_amount += item_total
        
        validated_items.append({
            "product_id": str(product["_id"]),
            "product_name": product["name"],
            "price": product["price"],
            "quantity": requested_qty,
            "total": item_total
        })
    
    if not validated_items:
         raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid items found in order"
        )

    # Generate unique order number
    order_number = generate_order_number()
    while await db.orders.find_one({"order_number": order_number}):
        order_number = generate_order_number()
    
    # Create order document
    current_time = get_current_timestamp()
    order_doc = {
        "business_id": business_id,
        "order_number": order_number,
        "customer_phone": customer_phone,
        "customer_name": customer_name,
        "items": validated_items,
        "subtotal": total_amount,
        "tax": 0.0,
        "total": total_amount,
        "status": "pending",
        "delivery_address": delivery_address,
        "notes": notes,
        "whatsapp_message_id": whatsapp_message_id,
        "created_at": current_time,
        "updated_at": current_time
    }
    
    result = await db.orders.insert_one(order_doc)
    order_id = str(result.inserted_id)
    
    # Update product stock
    for item in validated_items:
        await db.products.update_one(
            {"_id": ObjectId(item["product_id"])},
            {"$inc": {"stock_quantity": -item["quantity"]}}
        )
    
    # Update or create customer record
    await update_customer_record(db, business_id, customer_phone, customer_name, total_amount)
    
    return {
        "order_id": order_id,
        "order_number": order_number,
        "total": total_amount,
        "items": validated_items,
        "customer_phone": customer_phone,
        "business_name": business["name"],
        "currency": business.get("currency", "KES")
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
                    "name": name, 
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
