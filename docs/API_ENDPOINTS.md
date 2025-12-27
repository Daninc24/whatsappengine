# API Endpoints Documentation

## Base URL
```
http://localhost:8000/api/v1
```

## Authentication Endpoints

### POST /auth/register
Register a new merchant account.

**Request Body:**
```json
{
  "phone_number": "+254712345678",
  "password": "password123",
  "full_name": "John Doe",
  "email": "john@example.com"
}
```

**Response:**
```json
{
  "message": "User registered successfully. Please verify with OTP.",
  "user_id": "user_id",
  "otp": "123456"
}
```

### POST /auth/verify-otp
Verify phone number with OTP.

**Request Body:**
```json
{
  "phone_number": "+254712345678",
  "otp": "123456"
}
```

### POST /auth/login
Login to merchant account.

**Request Body:**
```json
{
  "phone_number": "+254712345678",
  "password": "password123"
}
```

**Response:**
```json
{
  "access_token": "jwt_token",
  "token_type": "bearer"
}
```

### GET /auth/me
Get current user information.

**Headers:**
```
Authorization: Bearer jwt_token
```

## Business/Merchant Endpoints

### POST /merchants/business
Create a new business.

**Headers:**
```
Authorization: Bearer jwt_token
```

**Request Body:**
```json
{
  "name": "My Store",
  "whatsapp_number": "+254712345678",
  "location": "Nairobi, Kenya",
  "currency": "KES",
  "description": "Best products in town"
}
```

### GET /merchants/business
Get merchant's business information.

### PUT /merchants/business
Update business information.

### GET /merchants/dashboard
Get dashboard data with stats and recent orders.

## Product Endpoints

### POST /products/
Create a new product.

**Request Body:**
```json
{
  "name": "Product Name",
  "price": 1000.00,
  "description": "Product description",
  "image_url": "https://example.com/image.jpg",
  "stock_quantity": 50,
  "category": "Electronics"
}
```

### GET /products/
Get all products for the merchant.

### GET /products/{product_id}
Get specific product details.

### PUT /products/{product_id}
Update product information.

### DELETE /products/{product_id}
Delete a product.

## Order Endpoints

### POST /orders/
Create a new order.

**Request Body:**
```json
{
  "customer_phone": "+254712345678",
  "customer_name": "Jane Doe",
  "items": [
    {
      "product_id": "product_id",
      "product_name": "Product Name",
      "price": 1000.00,
      "quantity": 2,
      "total": 2000.00
    }
  ],
  "delivery_address": "123 Main St, Nairobi",
  "notes": "Please call when you arrive"
}
```

### GET /orders/
Get all orders for the merchant.

**Query Parameters:**
- `status_filter`: Filter by order status (pending, confirmed, paid, delivered)

### GET /orders/{order_id}
Get specific order details.

### PUT /orders/{order_id}/status
Update order status.

**Request Body:**
```json
{
  "new_status": "confirmed"
}
```

## Payment Endpoints

### POST /payments/mpesa/stk-push
Initiate M-Pesa STK Push payment.

**Request Body:**
```json
{
  "order_id": "order_id",
  "amount": 2000.00,
  "method": "mpesa",
  "phone_number": "+254712345678"
}
```

### POST /payments/card
Initiate card payment.

### GET /payments/{payment_id}/status
Get payment status.

### POST /payments/confirm/{transaction_id}
Manually confirm payment (for testing).

## Webhook Endpoints

### POST /webhooks/whatsapp
WhatsApp webhook for receiving messages.

### GET /webhooks/whatsapp
WhatsApp webhook verification.

### POST /webhooks/mpesa
M-Pesa payment callback webhook.

## Public Store Endpoints

### GET /store/{store_slug}
Get public store information and products.

**Response:**
```json
{
  "business_name": "My Store",
  "description": "Best products in town",
  "logo_url": "https://example.com/logo.jpg",
  "whatsapp_number": "+254712345678",
  "products": [
    {
      "id": "product_id",
      "name": "Product Name",
      "price": 1000.00,
      "description": "Product description",
      "image_url": "https://example.com/image.jpg",
      "stock_quantity": 50,
      "is_active": true
    }
  ]
}
```

## Error Responses

All endpoints return errors in the following format:

```json
{
  "detail": "Error message"
}
```

Common HTTP status codes:
- 200: Success
- 201: Created
- 400: Bad Request
- 401: Unauthorized
- 403: Forbidden
- 404: Not Found
- 422: Validation Error
- 500: Internal Server Error