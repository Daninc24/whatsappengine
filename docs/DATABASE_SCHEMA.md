# MongoDB Database Schema

## Collections Overview

The WhatsApp Commerce Engine uses MongoDB with the following collections:

1. **users** - User accounts (merchants)
2. **businesses** - Business/store information
3. **products** - Product catalog
4. **orders** - Customer orders
5. **payments** - Payment transactions
6. **customers** - Customer information
7. **subscriptions** - Subscription plans (future)
8. **webhooks** - Webhook logs

## Collection Schemas

### users
```javascript
{
  _id: ObjectId,
  phone_number: String, // Unique, indexed
  password_hash: String,
  full_name: String,
  email: String, // Optional, unique if provided
  role: String, // "merchant" | "admin"
  is_verified: Boolean,
  is_active: Boolean,
  otp: String, // Temporary OTP for verification
  otp_expires_at: Date,
  created_at: Date,
  updated_at: Date
}
```

**Indexes:**
- `phone_number` (unique)
- `email` (unique, sparse)
- `created_at`

### businesses
```javascript
{
  _id: ObjectId,
  owner_id: String, // Reference to users._id
  name: String,
  whatsapp_number: String, // Unique, indexed
  location: String,
  currency: String, // "KES", "USD", etc.
  description: String,
  store_slug: String, // Unique URL slug
  logo_url: String,
  is_active: Boolean,
  subscription_tier: String, // "free" | "basic" | "premium"
  subscription_expires_at: Date,
  created_at: Date,
  updated_at: Date
}
```

**Indexes:**
- `owner_id`
- `whatsapp_number` (unique)
- `store_slug` (unique)
- `created_at`

### products
```javascript
{
  _id: ObjectId,
  business_id: String, // Reference to businesses._id
  name: String,
  price: Number, // Decimal price
  description: String,
  image_url: String,
  stock_quantity: Number,
  category: String,
  is_active: Boolean,
  created_at: Date,
  updated_at: Date
}
```

**Indexes:**
- `business_id`
- `name` (text index for search)
- `is_active`
- `created_at`

### orders
```javascript
{
  _id: ObjectId,
  business_id: String, // Reference to businesses._id
  order_number: String, // Unique order identifier
  customer_phone: String,
  customer_name: String,
  items: [
    {
      product_id: String,
      product_name: String,
      price: Number,
      quantity: Number,
      total: Number
    }
  ],
  subtotal: Number,
  tax: Number,
  total: Number,
  status: String, // "pending" | "confirmed" | "paid" | "processing" | "shipped" | "delivered" | "cancelled"
  delivery_address: String,
  notes: String,
  whatsapp_message_id: String, // Reference to WhatsApp message
  created_at: Date,
  updated_at: Date
}
```

**Indexes:**
- `business_id`
- `customer_phone`
- `status`
- `order_number` (unique)
- `created_at`

### payments
```javascript
{
  _id: ObjectId,
  order_id: String, // Reference to orders._id
  transaction_id: String, // Unique transaction identifier
  amount: Number,
  method: String, // "mpesa" | "card"
  status: String, // "pending" | "processing" | "completed" | "failed" | "cancelled"
  phone_number: String, // For M-Pesa payments
  external_reference: String, // External payment gateway reference
  gateway_response: Object, // Full response from payment gateway
  created_at: Date,
  updated_at: Date
}
```

**Indexes:**
- `order_id`
- `transaction_id` (unique)
- `status`
- `created_at`

### customers
```javascript
{
  _id: ObjectId,
  business_id: String, // Reference to businesses._id
  phone_number: String,
  name: String,
  email: String,
  total_orders: Number,
  total_spent: Number,
  last_order_date: Date,
  notes: String, // Merchant notes about customer
  created_at: Date,
  updated_at: Date
}
```

**Indexes:**
- `business_id`
- `phone_number`
- `created_at`

### subscriptions (Future Implementation)
```javascript
{
  _id: ObjectId,
  business_id: String, // Reference to businesses._id
  plan: String, // "free" | "basic" | "premium"
  status: String, // "active" | "cancelled" | "expired"
  current_period_start: Date,
  current_period_end: Date,
  cancel_at_period_end: Boolean,
  stripe_subscription_id: String,
  created_at: Date,
  updated_at: Date
}
```

### webhooks
```javascript
{
  _id: ObjectId,
  type: String, // "whatsapp" | "mpesa" | "stripe"
  source: String, // Source identifier
  event_type: String,
  data: Object, // Full webhook payload
  processed: Boolean,
  processing_attempts: Number,
  last_processing_error: String,
  created_at: Date,
  processed_at: Date
}
```

**Indexes:**
- `type`
- `processed`
- `created_at`

## Relationships

```
users (1) -> (1) businesses
businesses (1) -> (*) products
businesses (1) -> (*) orders
businesses (1) -> (*) customers
orders (1) -> (*) payments
```

## Data Validation Rules

### Phone Numbers
- Must be in Kenyan format: `+254XXXXXXXXX`
- Validated using regex: `^\+254[17]\d{8}$`

### Prices
- Must be positive numbers
- Stored as decimal values
- Currency specified at business level

### Order Numbers
- Auto-generated 8-character alphanumeric codes
- Must be unique across all orders

### Transaction IDs
- Auto-generated 12-character alphanumeric codes
- Must be unique across all payments

## Scaling Considerations

### Sharding Strategy
- Shard by `business_id` for products, orders, customers
- Shard by `phone_number` for users
- Keep businesses collection unsharded (relatively small)

### Indexing Strategy
- Compound indexes for common query patterns
- Text indexes for product search
- TTL indexes for temporary data (OTPs, sessions)

### Data Archiving
- Archive old orders (>1 year) to separate collection
- Archive processed webhooks (>30 days)
- Implement soft deletes for important data

## Multi-Country Expansion

### Additional Fields for Scaling
```javascript
// Add to businesses collection
{
  country_code: String, // "KE", "NG", "GH", etc.
  timezone: String, // "Africa/Nairobi"
  locale: String, // "en-KE", "sw-KE"
}

// Add to orders collection
{
  currency: String, // Override business currency if needed
  exchange_rate: Number, // For multi-currency support
}
```

### Country-Specific Collections
- `payment_providers_{country}` - Country-specific payment methods
- `tax_rates_{country}` - Country-specific tax configurations
- `shipping_zones_{country}` - Delivery zones and rates