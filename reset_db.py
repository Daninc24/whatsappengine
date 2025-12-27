#!/usr/bin/env python3
"""
Reset database script - clears all collections for fresh start
"""
import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from motor.motor_asyncio import AsyncIOMotorClient
from config import settings

async def reset_database():
    """Reset the database by dropping all collections"""
    print("🗑️  Resetting database...")
    
    try:
        # Connect to MongoDB
        client = AsyncIOMotorClient(settings.mongodb_url)
        db = client[settings.database_name]
        
        # Get all collection names
        collections = await db.list_collection_names()
        
        if collections:
            print(f"📦 Found {len(collections)} collections: {', '.join(collections)}")
            
            # Drop all collections
            for collection_name in collections:
                await db[collection_name].drop()
                print(f"✅ Dropped collection: {collection_name}")
        else:
            print("📦 No collections found")
        
        # Close connection
        client.close()
        
        print("🎉 Database reset completed!")
        print("💡 Restart the server to recreate indexes")
        
    except Exception as e:
        print(f"❌ Error resetting database: {e}")
        return False
    
    return True

if __name__ == "__main__":
    asyncio.run(reset_database())