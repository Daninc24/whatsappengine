"""
Input validation and sanitization utilities
"""
import re
import bleach
from typing import Optional, Any
from fastapi import HTTPException, status

# Allowed HTML tags for rich text (if needed)
ALLOWED_TAGS = []
ALLOWED_ATTRIBUTES = {}

def sanitize_string(value: str, max_length: Optional[int] = None, allow_html: bool = False) -> str:
    """
    Sanitize string input to prevent XSS attacks
    
    Args:
        value: Input string
        max_length: Maximum allowed length
        allow_html: Whether to allow HTML tags (default: False)
    
    Returns:
        Sanitized string
    """
    if not isinstance(value, str):
        raise ValueError("Input must be a string")
    
    # Strip whitespace
    value = value.strip()
    
    # Check length
    if max_length and len(value) > max_length:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Input exceeds maximum length of {max_length} characters"
        )
    
    # Sanitize HTML if not allowed
    if not allow_html:
        value = bleach.clean(value, tags=[], strip=True)
    
    return value

def validate_phone_number(phone: str) -> str:
    """
    Validate and sanitize phone number
    
    Args:
        phone: Phone number string
    
    Returns:
        Validated phone number
    
    Raises:
        HTTPException: If phone number is invalid
    """
    if not phone:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Phone number is required"
        )
    
    # Remove all non-digit characters except +
    phone = re.sub(r'[^\d+]', '', phone)
    
    # Kenyan phone number validation
    pattern = r'^\+254[0-9]\d{8}$'
    if not re.match(pattern, phone):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid phone number format. Use format: +254XXXXXXXXX"
        )
    
    return phone

def validate_email(email: str) -> str:
    """
    Validate and sanitize email address
    
    Args:
        email: Email string
    
    Returns:
        Validated email
    
    Raises:
        HTTPException: If email is invalid
    """
    if not email:
        return ""
    
    email = email.strip().lower()
    
    # Basic email validation
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email format"
        )
    
    # Check length
    if len(email) > 254:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email address is too long"
        )
    
    return email

def validate_price(price: float, min_price: float = 0.0, max_price: float = 10000000.0) -> float:
    """
    Validate price value
    
    Args:
        price: Price value
        min_price: Minimum allowed price
        max_price: Maximum allowed price
    
    Returns:
        Validated price
    
    Raises:
        HTTPException: If price is invalid
    """
    if not isinstance(price, (int, float)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Price must be a number"
        )
    
    if price < min_price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Price must be at least {min_price}"
        )
    
    if price > max_price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Price cannot exceed {max_price}"
        )
    
    # Round to 2 decimal places
    return round(float(price), 2)

def validate_quantity(quantity: int, min_quantity: int = 1, max_quantity: int = 10000) -> int:
    """
    Validate quantity value
    
    Args:
        quantity: Quantity value
        min_quantity: Minimum allowed quantity
        max_quantity: Maximum allowed quantity
    
    Returns:
        Validated quantity
    
    Raises:
        HTTPException: If quantity is invalid
    """
    if not isinstance(quantity, int):
        try:
            quantity = int(quantity)
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Quantity must be an integer"
            )
    
    if quantity < min_quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Quantity must be at least {min_quantity}"
        )
    
    if quantity > max_quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Quantity cannot exceed {max_quantity}"
        )
    
    return quantity

def sanitize_object_id(object_id: str) -> str:
    """
    Validate MongoDB ObjectId format
    
    Args:
        object_id: ObjectId string
    
    Returns:
        Validated ObjectId string
    
    Raises:
        HTTPException: If ObjectId is invalid
    """
    if not object_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Object ID is required"
        )
    
    # MongoDB ObjectId is 24 hex characters
    pattern = r'^[0-9a-fA-F]{24}$'
    if not re.match(pattern, object_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid object ID format"
        )
    
    return object_id

def validate_url(url: str, allowed_schemes: list = ["http", "https"]) -> str:
    """
    Validate and sanitize URL
    
    Args:
        url: URL string
        allowed_schemes: Allowed URL schemes
    
    Returns:
        Validated URL
    
    Raises:
        HTTPException: If URL is invalid
    """
    if not url:
        return ""
    
    url = url.strip()
    
    # Basic URL validation
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        
        if not parsed.scheme:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="URL must include a scheme (http:// or https://)"
            )
        
        if parsed.scheme not in allowed_schemes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"URL scheme must be one of: {', '.join(allowed_schemes)}"
            )
        
        if not parsed.netloc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid URL format"
            )
        
        return url
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid URL format: {str(e)}"
        )

def sanitize_input(data: Any, field_type: str = "string") -> Any:
    """
    Generic input sanitization based on field type
    
    Args:
        data: Input data
        field_type: Type of field (string, number, email, phone, etc.)
    
    Returns:
        Sanitized data
    """
    if data is None:
        return None
    
    if field_type == "string":
        return sanitize_string(str(data))
    elif field_type == "email":
        return validate_email(str(data))
    elif field_type == "phone":
        return validate_phone_number(str(data))
    elif field_type == "number":
        try:
            return float(data)
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid number format"
            )
    else:
        return data

