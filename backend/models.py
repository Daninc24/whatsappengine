from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
import re

class UserRole(str, Enum):
    MERCHANT = "merchant"
    ADMIN = "admin"

class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PAID = "paid"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"

class PaymentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class PaymentMethod(str, Enum):
    MPESA = "mpesa"
    CARD = "card"

class SubscriptionTier(str, Enum):
    FREE = "free"
    BASIC = "basic"
    PREMIUM = "premium"

# User Models
class UserCreate(BaseModel):
    phone_number: str
    password: str
    full_name: str
    email: Optional[str] = None
    
    @validator('phone_number')
    def validate_phone_number(cls, v):
        # Kenyan phone number format - allow 9 digits after 254
        pattern = r'^\+254[0-9]\d{8}$'
        if not re.match(pattern, v):
            raise ValueError('Invalid Kenyan phone number format')
        return v
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError('Password must be at least 6 characters long')
        if len(v.encode('utf-8')) > 72:
            raise ValueError('Password is too long (max 72 bytes)')
        return v

class UserLogin(BaseModel):
    phone_number: str
    password: str

class OTPVerify(BaseModel):
    phone_number: str
    otp: str

class User(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    phone_number: str
    full_name: str
    email: Optional[str] = None
    role: UserRole = UserRole.MERCHANT
    is_verified: bool = False
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

# Business Models
class BusinessCreate(BaseModel):
    name: str
    whatsapp_number: str
    location: str
    currency: str = "KES"
    description: Optional[str] = None
    category: Optional[str] = None
    business_hours: Optional[str] = None
    welcome_message: Optional[str] = None
    theme: Optional[str] = "green"
    
    @validator('whatsapp_number')
    def validate_whatsapp_number(cls, v):
        pattern = r'^\+254[0-9]\d{8}$'
        if not re.match(pattern, v):
            raise ValueError('Invalid WhatsApp number format')
        return v

class Business(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    owner_id: str
    name: str
    whatsapp_number: str
    location: str
    currency: str
    description: Optional[str] = None
    category: Optional[str] = None
    business_hours: Optional[str] = None
    welcome_message: Optional[str] = None
    theme: Optional[str] = "green"
    store_slug: str
    logo_url: Optional[str] = None
    is_active: bool = True
    subscription_tier: SubscriptionTier = SubscriptionTier.FREE
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

# Product Models
class ProductCreate(BaseModel):
    name: str
    price: float
    description: Optional[str] = None
    image_url: Optional[str] = None
    stock_quantity: int = 0
    category: Optional[str] = None
    sku: Optional[str] = None
    weight: Optional[float] = None
    dimensions: Optional[str] = None
    tags: Optional[List[str]] = []
    discount_price: Optional[float] = None
    discount_percentage: Optional[float] = None
    min_order_quantity: Optional[int] = 1
    max_order_quantity: Optional[int] = None
    low_stock_threshold: Optional[int] = 5
    is_featured: Optional[bool] = False
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    
    @validator('price')
    def validate_price(cls, v):
        if v <= 0:
            raise ValueError('Price must be greater than 0')
        return v
    
    @validator('discount_price')
    def validate_discount_price(cls, v, values):
        if v is not None and 'price' in values and v >= values['price']:
            raise ValueError('Discount price must be less than regular price')
        return v
    
    @validator('discount_percentage')
    def validate_discount_percentage(cls, v):
        if v is not None and (v < 0 or v > 100):
            raise ValueError('Discount percentage must be between 0 and 100')
        return v

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    price: Optional[float] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    stock_quantity: Optional[int] = None
    category: Optional[str] = None
    sku: Optional[str] = None
    weight: Optional[float] = None
    dimensions: Optional[str] = None
    tags: Optional[List[str]] = None
    discount_price: Optional[float] = None
    discount_percentage: Optional[float] = None
    min_order_quantity: Optional[int] = None
    max_order_quantity: Optional[int] = None
    low_stock_threshold: Optional[int] = None
    is_featured: Optional[bool] = None
    is_active: Optional[bool] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None

class Product(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    business_id: str
    name: str
    price: float
    description: Optional[str] = None
    image_url: Optional[str] = None
    stock_quantity: int
    category: Optional[str] = None
    sku: Optional[str] = None
    weight: Optional[float] = None
    dimensions: Optional[str] = None
    tags: Optional[List[str]] = []
    discount_price: Optional[float] = None
    discount_percentage: Optional[float] = None
    min_order_quantity: Optional[int] = 1
    max_order_quantity: Optional[int] = None
    low_stock_threshold: Optional[int] = 5
    is_featured: bool = False
    is_active: bool = True
    views_count: int = 0
    sales_count: int = 0
    rating: Optional[float] = None
    review_count: int = 0
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

class ProductBulkUpdate(BaseModel):
    product_ids: List[str]
    updates: ProductUpdate

class ProductAnalytics(BaseModel):
    product_id: str
    views: int = 0
    sales: int = 0
    revenue: float = 0.0
    conversion_rate: float = 0.0
    avg_rating: float = 0.0

# Order Models
class OrderItem(BaseModel):
    product_id: str
    product_name: str
    price: float
    quantity: int
    total: float

class OrderCreate(BaseModel):
    customer_phone: str
    customer_name: str
    items: List[OrderItem]
    delivery_address: Optional[str] = None
    notes: Optional[str] = None

class Order(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    business_id: str
    order_number: str
    customer_phone: str
    customer_name: str
    items: List[OrderItem]
    subtotal: float
    tax: float = 0.0
    total: float
    status: OrderStatus = OrderStatus.PENDING
    delivery_address: Optional[str] = None
    notes: Optional[str] = None
    whatsapp_message_id: Optional[str] = None
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

# Payment Models
class PaymentCreate(BaseModel):
    order_id: str
    amount: float
    method: PaymentMethod
    phone_number: Optional[str] = None  # For M-Pesa

class Payment(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    order_id: str
    transaction_id: str
    amount: float
    method: PaymentMethod
    status: PaymentStatus = PaymentStatus.PENDING
    phone_number: Optional[str] = None
    external_reference: Optional[str] = None
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

# Customer Models
class Customer(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    business_id: str
    phone_number: str
    name: str
    total_orders: int = 0
    total_spent: float = 0.0
    last_order_date: Optional[datetime] = None
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default_factory=datetime.utcnow)

# WhatsApp Models
class WhatsAppMessage(BaseModel):
    from_number: str
    to_number: str
    message_body: str
    message_id: str
    timestamp: datetime

# Response Models
class Token(BaseModel):
    access_token: str
    token_type: str

class StorePublic(BaseModel):
    business_name: str
    description: Optional[str]
    logo_url: Optional[str]
    whatsapp_number: str
    products: List[Product]