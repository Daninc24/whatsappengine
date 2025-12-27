import secrets
import string
import re
from datetime import datetime
from typing import Optional
import unicodedata

def generate_order_number() -> str:
    """Generate unique 8-character order number"""
    return ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))

def generate_transaction_id() -> str:
    """Generate unique 12-character transaction ID"""
    return ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(12))

def generate_store_slug(business_name: str) -> str:
    """Generate URL-friendly store slug from business name"""
    # Convert to lowercase and remove special characters
    slug = business_name.lower()
    
    # Remove accents and special characters
    slug = unicodedata.normalize('NFKD', slug)
    slug = slug.encode('ascii', 'ignore').decode('ascii')
    
    # Replace spaces and special chars with hyphens
    slug = re.sub(r'[^a-z0-9]+', '-', slug)
    
    # Remove leading/trailing hyphens
    slug = slug.strip('-')
    
    # Add random suffix to ensure uniqueness
    random_suffix = ''.join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(4))
    
    return f"{slug}-{random_suffix}"

def get_current_timestamp() -> datetime:
    """Get current UTC timestamp"""
    return datetime.utcnow()

def format_phone_number(phone: str) -> str:
    """Format phone number to Kenyan standard (+254XXXXXXXXX)"""
    # Remove all non-digits
    digits = re.sub(r'\D', '', phone)
    
    # Handle different formats
    if digits.startswith('254'):
        return f"+{digits}"
    elif digits.startswith('0'):
        return f"+254{digits[1:]}"
    elif len(digits) == 9:
        return f"+254{digits}"
    else:
        return phone  # Return original if can't format

def validate_kenyan_phone(phone: str) -> bool:
    """Validate Kenyan phone number format"""
    pattern = r'^\+254[17]\d{8}$'
    return bool(re.match(pattern, phone))

def generate_otp() -> str:
    """Generate 6-digit OTP"""
    return ''.join(secrets.choice(string.digits) for _ in range(6))

def calculate_order_total(items: list) -> tuple:
    """Calculate order subtotal and total from items"""
    subtotal = sum(item.get('total', 0) for item in items)
    tax = 0.0  # No tax for now, can be configured later
    total = subtotal + tax
    return subtotal, tax, total

def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe storage"""
    # Remove path separators and other dangerous characters
    filename = re.sub(r'[<>:"/\\|?*]', '', filename)
    # Limit length
    if len(filename) > 255:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        filename = f"{name[:250]}.{ext}" if ext else name[:255]
    return filename

def mask_phone_number(phone: str) -> str:
    """Mask phone number for privacy (e.g., +254712***678)"""
    if len(phone) < 8:
        return phone
    return f"{phone[:7]}***{phone[-3:]}"

def format_currency(amount: float, currency: str = "KES") -> str:
    """Format currency amount"""
    if currency == "KES":
        return f"KES {amount:,.2f}"
    elif currency == "USD":
        return f"${amount:,.2f}"
    else:
        return f"{currency} {amount:,.2f}"

def is_business_hours() -> bool:
    """Check if current time is within business hours (8 AM - 8 PM EAT)"""
    # This is a simple implementation - can be made configurable per business
    current_hour = datetime.utcnow().hour + 3  # EAT is UTC+3
    return 8 <= current_hour <= 20

def generate_invoice_number(business_id: str) -> str:
    """Generate invoice number"""
    timestamp = datetime.utcnow().strftime("%Y%m%d")
    random_part = ''.join(secrets.choice(string.digits) for _ in range(4))
    return f"INV-{timestamp}-{random_part}"

def generate_sku() -> str:
    """Generate unique SKU for products"""
    timestamp = datetime.utcnow().strftime("%y%m%d")
    random_part = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(4))
    return f"SKU-{timestamp}-{random_part}"

def calculate_discount_price(price: float, discount_percentage: float) -> float:
    """Calculate discounted price"""
    return price * (1 - discount_percentage / 100)

def get_stock_status(stock_quantity: int, low_stock_threshold: int = 5) -> str:
    """Get stock status based on quantity"""
    if stock_quantity == 0:
        return "out_of_stock"
    elif stock_quantity <= low_stock_threshold:
        return "low_stock"
    else:
        return "in_stock"

def validate_product_data(product_data: dict) -> dict:
    """Validate and clean product data"""
    # Auto-generate SKU if not provided
    if not product_data.get('sku'):
        product_data['sku'] = generate_sku()
    
    # Calculate discount price if percentage is provided
    if product_data.get('discount_percentage') and not product_data.get('discount_price'):
        product_data['discount_price'] = calculate_discount_price(
            product_data['price'], 
            product_data['discount_percentage']
        )
    
    # Set default values
    product_data.setdefault('min_order_quantity', 1)
    product_data.setdefault('low_stock_threshold', 5)
    product_data.setdefault('is_featured', False)
    product_data.setdefault('tags', [])
    
    return product_data