from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import IndexModel, ASCENDING, TEXT
from config import settings
import logging

logger = logging.getLogger(__name__)

class Database:
    client: AsyncIOMotorClient = None
    database = None

db = Database()

async def get_database():
    return db.database

async def init_db():
    """Initialize database connection and create indexes"""
    try:
        db.client = AsyncIOMotorClient(settings.mongodb_url)
        db.database = db.client[settings.database_name]
        
        # Test connection
        await db.client.admin.command('ping')
        logger.info("Connected to MongoDB successfully")
        
        # Create indexes
        await create_indexes()
        
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        raise

async def create_indexes():
    """Create database indexes for optimal performance"""
    
    try:
        # Users collection indexes
        users_indexes = [
            IndexModel([("phone_number", ASCENDING)], unique=True),
            IndexModel([("email", ASCENDING)], unique=True, sparse=True),
            IndexModel([("created_at", ASCENDING)])
        ]
        try:
            await db.database.users.create_indexes(users_indexes)
        except Exception as e:
            logger.warning(f"Could not create users indexes: {e}")
        
        # Businesses collection indexes
        businesses_indexes = [
            IndexModel([("owner_id", ASCENDING)]),
            IndexModel([("whatsapp_number", ASCENDING)], unique=True),
            IndexModel([("store_slug", ASCENDING)], unique=True),
            IndexModel([("created_at", ASCENDING)])
        ]
        try:
            await db.database.businesses.create_indexes(businesses_indexes)
        except Exception as e:
            logger.warning(f"Could not create businesses indexes (likely due to duplicate data): {e}")
            logger.info("Run 'python3 fix_database_indexes.py' to clean up duplicate data")
        
        # Products collection indexes
        products_indexes = [
            IndexModel([("business_id", ASCENDING)]),
            IndexModel([("name", TEXT)]),
            IndexModel([("is_active", ASCENDING)]),
            IndexModel([("created_at", ASCENDING)])
        ]
        try:
            await db.database.products.create_indexes(products_indexes)
        except Exception as e:
            logger.warning(f"Could not create products indexes: {e}")
        
        # Orders collection indexes
        orders_indexes = [
            IndexModel([("business_id", ASCENDING)]),
            IndexModel([("customer_phone", ASCENDING)]),
            IndexModel([("status", ASCENDING)]),
            IndexModel([("created_at", ASCENDING)]),
            IndexModel([("order_number", ASCENDING)], unique=True)
        ]
        try:
            await db.database.orders.create_indexes(orders_indexes)
        except Exception as e:
            logger.warning(f"Could not create orders indexes: {e}")
        
        # Payments collection indexes
        payments_indexes = [
            IndexModel([("order_id", ASCENDING)]),
            IndexModel([("transaction_id", ASCENDING)], unique=True),
            IndexModel([("status", ASCENDING)]),
            IndexModel([("created_at", ASCENDING)])
        ]
        try:
            await db.database.payments.create_indexes(payments_indexes)
        except Exception as e:
            logger.warning(f"Could not create payments indexes: {e}")
        
        # Customers collection indexes
        customers_indexes = [
            IndexModel([("business_id", ASCENDING)]),
            IndexModel([("phone_number", ASCENDING)]),
            IndexModel([("created_at", ASCENDING)])
        ]
        try:
            await db.database.customers.create_indexes(customers_indexes)
        except Exception as e:
            logger.warning(f"Could not create customers indexes: {e}")
        
        logger.info("Database indexes creation completed")
        
    except Exception as e:
        logger.error(f"Error during index creation: {e}")
        # Don't raise the exception - let the app continue without some indexes

async def close_db():
    """Close database connection"""
    if db.client:
        db.client.close()
        logger.info("Database connection closed")