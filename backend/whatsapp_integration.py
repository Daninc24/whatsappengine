import httpx
import json
from typing import Dict, List, Optional
from config import settings

class WhatsAppIntegration:
    def __init__(self):
        self.access_token = settings.whatsapp_token
        self.phone_number_id = settings.whatsapp_phone_number_id
        self.base_url = "https://graph.facebook.com/v18.0"
    
    async def send_message_safe(
        self,
        to_phone: str,
        message: str
    ) -> bool:
        """Send a WhatsApp message safely (catching exceptions)"""
        try:
            result = await self.send_message(to_phone, message)
            return result.get("success", False)
        except Exception as e:
            print(f"Error sending WhatsApp message to {to_phone}: {e}")
            return False

    async def send_message(
        self,
        to_phone: str,
        message: str,
        message_type: str = "text"
    ) -> Dict:
        """Send a WhatsApp message"""
        
        if not self.access_token or not self.phone_number_id:
            return {
                "success": False,
                "error": "WhatsApp credentials not configured"
            }
        
        # Format phone number (remove + if present)
        to_phone = to_phone.replace("+", "")
        
        payload = {
            "messaging_product": "whatsapp",
            "to": to_phone,
            "type": message_type,
            "text": {
                "body": message
            }
        }
        
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/{self.phone_number_id}/messages",
                    json=payload,
                    headers=headers,
                    timeout=30
                )
                
                data = response.json()
                
                if response.status_code == 200:
                    return {
                        "success": True,
                        "message_id": data.get("messages", [{}])[0].get("id"),
                        "status": "sent"
                    }
                else:
                    print(f"WhatsApp API Error: {data}")
                    return {
                        "success": False,
                        "error": data.get("error", {}).get("message", "Failed to send message"),
                        "error_code": data.get("error", {}).get("code")
                    }
                    
        except Exception as e:
            return {
                "success": False,
                "error": f"Network error: {str(e)}"
            }
    
    async def send_template_message(
        self,
        to_phone: str,
        template_name: str,
        language_code: str = "en",
        parameters: List[str] = None
    ) -> Dict:
        """Send a WhatsApp template message"""
        
        if not self.access_token or not self.phone_number_id:
            return {
                "success": False,
                "error": "WhatsApp credentials not configured"
            }
        
        # Format phone number
        to_phone = to_phone.replace("+", "")
        
        # Build template payload
        template_payload = {
            "name": template_name,
            "language": {
                "code": language_code
            }
        }
        
        # Add parameters if provided
        if parameters:
            template_payload["components"] = [
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": param} for param in parameters
                    ]
                }
            ]
        
        payload = {
            "messaging_product": "whatsapp",
            "to": to_phone,
            "type": "template",
            "template": template_payload
        }
        
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/{self.phone_number_id}/messages",
                    json=payload,
                    headers=headers,
                    timeout=30
                )
                
                data = response.json()
                
                if response.status_code == 200:
                    return {
                        "success": True,
                        "message_id": data.get("messages", [{}])[0].get("id"),
                        "status": "sent"
                    }
                else:
                    return {
                        "success": False,
                        "error": data.get("error", {}).get("message", "Failed to send template"),
                        "error_code": data.get("error", {}).get("code")
                    }
                    
        except Exception as e:
            return {
                "success": False,
                "error": f"Network error: {str(e)}"
            }
    
    def parse_incoming_message(self, webhook_data: Dict) -> Optional[Dict]:
        """Parse incoming WhatsApp message from webhook"""
        try:
            entry = webhook_data.get("entry", [{}])[0]
            changes = entry.get("changes", [{}])[0]
            value = changes.get("value", {})
            
            if "messages" not in value:
                return None
            
            message = value["messages"][0]
            contact = value.get("contacts", [{}])[0]
            
            return {
                "message_id": message.get("id"),
                "from_phone": message.get("from"),
                "contact_name": contact.get("profile", {}).get("name", ""),
                "message_type": message.get("type"),
                "text_body": message.get("text", {}).get("body", ""),
                "timestamp": message.get("timestamp"),
                "business_phone": value.get("metadata", {}).get("phone_number_id")
            }
            
        except Exception as e:
            print(f"Error parsing WhatsApp message: {e}")
            return None
    
    def generate_order_confirmation_message(
        self,
        business_name: str,
        order_number: str,
        customer_name: str,
        items: List[Dict],
        total: float,
        currency: str = "KES"
    ) -> str:
        """Generate order confirmation message"""
        
        items_text = "\n".join([
            f"• {item['product_name']} x{item['quantity']} - {currency} {item['total']:,.2f}"
            for item in items
        ])
        
        message = f"""✅ *Order Confirmed!*

Hello {customer_name}! Your order has been received.

*Order Details:*
Order #: {order_number}
Business: {business_name}

*Items:*
{items_text}

*Total: {currency} {total:,.2f}*

We'll process your order and get back to you soon. Thank you for choosing us! 🙏"""
        
        return message
    
    def generate_payment_confirmation_message(
        self,
        business_name: str,
        order_number: str,
        customer_name: str,
        amount: float,
        currency: str = "KES",
        mpesa_receipt: str = None
    ) -> str:
        """Generate payment confirmation message"""
        
        receipt_text = f"\nM-Pesa Receipt: {mpesa_receipt}" if mpesa_receipt else ""
        
        message = f"""💰 *Payment Confirmed!*

Hello {customer_name}! Your payment has been received.

*Payment Details:*
Order #: {order_number}
Business: {business_name}
Amount: {currency} {amount:,.2f}{receipt_text}

Your order is now being processed. We'll notify you when it's ready for delivery/pickup. Thank you! 🎉"""
        
        return message
    
    def generate_order_status_message(
        self,
        business_name: str,
        order_number: str,
        customer_name: str,
        new_status: str
    ) -> str:
        """Generate order status update message"""
        
        status_messages = {
            "confirmed": "Your order has been confirmed and is being prepared.",
            "processing": "Your order is currently being processed.",
            "shipped": "Great news! Your order has been shipped and is on its way.",
            "delivered": "Your order has been delivered. Thank you for your business!",
            "cancelled": "Your order has been cancelled. If you have any questions, please contact us."
        }
        
        status_emojis = {
            "confirmed": "✅",
            "processing": "⚙️",
            "shipped": "🚚",
            "delivered": "📦",
            "cancelled": "❌"
        }
        
        emoji = status_emojis.get(new_status, "📋")
        status_text = status_messages.get(new_status, f"Your order status has been updated to {new_status}.")
        
        message = f"""{emoji} *Order Update*

Hello {customer_name}!

*Order #: {order_number}*
*Business: {business_name}*

{status_text}

Thank you for choosing us! 🙏"""
        
        return message

# Global instance
whatsapp = WhatsAppIntegration()

# Helper functions for message parsing
def parse_order_from_whatsapp_message(message_text: str) -> Optional[Dict]:
    """Parse order details from WhatsApp message"""
    # Enhanced parsing logic for different order formats
    message_lower = message_text.lower().strip()
    
    # Common order keywords
    order_keywords = ["order", "buy", "purchase", "want", "need", "get"]
    
    if not any(keyword in message_lower for keyword in order_keywords):
        return None
    
    # Try to extract items and quantities
    # Format examples:
    # "I want 2 phones and 1 charger"
    # "Order: Phone x2, Charger x1"
    # "Buy 3 headphones"
    
    items = []
    
    # Pattern 1: "Product x Quantity" format
    import re
    pattern1 = r'(\w+(?:\s+\w+)*)\s*x\s*(\d+)'
    matches1 = re.findall(pattern1, message_text, re.IGNORECASE)
    
    for product_name, quantity in matches1:
        items.append({
            "product_name": product_name.strip(),
            "quantity": int(quantity)
        })
    
    # Pattern 2: "Quantity Product" format
    pattern2 = r'(\d+)\s+(\w+(?:\s+\w+)*)'
    matches2 = re.findall(pattern2, message_text, re.IGNORECASE)
    
    for quantity, product_name in matches2:
        # Avoid duplicates from pattern 1
        if not any(item["product_name"].lower() == product_name.lower() for item in items):
            items.append({
                "product_name": product_name.strip(),
                "quantity": int(quantity)
            })
    
    return {"items": items} if items else None

async def send_order_confirmation(
    customer_phone: str,
    business_name: str,
    order_number: str,
    customer_name: str,
    items: List[Dict],
    total: float,
    currency: str = "KES"
) -> bool:
    """Send order confirmation via WhatsApp"""
    message = whatsapp.generate_order_confirmation_message(
        business_name, order_number, customer_name, items, total, currency
    )
    
    result = await whatsapp.send_message(customer_phone, message)
    return result.get("success", False)

async def send_payment_confirmation(
    customer_phone: str,
    business_name: str,
    order_number: str,
    customer_name: str,
    amount: float,
    currency: str = "KES",
    mpesa_receipt: str = None
) -> bool:
    """Send payment confirmation via WhatsApp"""
    message = whatsapp.generate_payment_confirmation_message(
        business_name, order_number, customer_name, amount, currency, mpesa_receipt
    )
    
    result = await whatsapp.send_message(customer_phone, message)
    return result.get("success", False)