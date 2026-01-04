#!/usr/bin/env python3
"""
Fix database index conflicts by cleaning up duplicate data
"""
import asyncio
import sys
import os

# Add backend to path
sys.path.append('backend')

from motor.motor_asyncio import AsyncIOMotorClient
from config import settings

async def fix_database_indexes():
    """Fix database index conflicts"""
    print("🔧 Fixing database index conflicts...")
    
    try:
        # Connect to database
        client = AsyncIOMotorClient(settings.mongodb_url)
        db = client[settings.database_name]
        
        print("✅ Connected to MongoDB")
        
        # Check for duplicate WhatsApp numbers in businesses
        print("🔍 Checking for duplicate WhatsApp numbers...")
        
        pipeline = [
            {"$group": {
                "_id": "$whatsapp_number",
                "count": {"$sum": 1},
                "docs": {"$push": "$$ROOT"}
            }},
            {"$match": {"count": {"$gt": 1}}}
        ]
        
        duplicates = await db.businesses.aggregate(pipeline).to_list(100)
        
        if duplicates:
            print(f"⚠️  Found {len(duplicates)} duplicate WhatsApp numbers")
            
            for dup in duplicates:
                whatsapp_number = dup["_id"]
                docs = dup["docs"]
                
                print(f"📱 WhatsApp number: {whatsapp_number}")
                print(f"   Found {len(docs)} businesses with this number")
                
                # Keep the first one, remove the rest
                keep_doc = docs[0]
                remove_docs = docs[1:]
                
                print(f"   Keeping: {keep_doc['name']} (ID: {keep_doc['_id']})")
                
                for doc in remove_docs:
                    print(f"   Removing: {doc['name']} (ID: {doc['_id']})")
                    await db.businesses.delete_one({"_id": doc["_id"]})
                    
                    # Also remove related products and orders
                    business_id = str(doc["_id"])
                    await db.products.delete_many({"business_id": business_id})
                    await db.orders.delete_many({"business_id": business_id})
                    await db.customers.delete_many({"business_id": business_id})
                    
                print(f"   ✅ Cleaned up duplicates for {whatsapp_number}")
        else:
            print("✅ No duplicate WhatsApp numbers found")
        
        # Check for duplicate store slugs
        print("🔍 Checking for duplicate store slugs...")
        
        pipeline = [
            {"$group": {
                "_id": "$store_slug",
                "count": {"$sum": 1},
                "docs": {"$push": "$$ROOT"}
            }},
            {"$match": {"count": {"$gt": 1}}}
        ]
        
        slug_duplicates = await db.businesses.aggregate(pipeline).to_list(100)
        
        if slug_duplicates:
            print(f"⚠️  Found {len(slug_duplicates)} duplicate store slugs")
            
            for dup in slug_duplicates:
                store_slug = dup["_id"]
                docs = dup["docs"]
                
                print(f"🏪 Store slug: {store_slug}")
                
                # Update slugs to make them unique
                for i, doc in enumerate(docs):
                    if i == 0:
                        continue  # Keep the first one as is
                    
                    new_slug = f"{store_slug}-{i}"
                    print(f"   Updating {doc['name']} slug to: {new_slug}")
                    
                    await db.businesses.update_one(
                        {"_id": doc["_id"]},
                        {"$set": {"store_slug": new_slug}}
                    )
        else:
            print("✅ No duplicate store slugs found")
        
        # Drop existing indexes that might be causing conflicts
        print("🗑️  Dropping existing indexes...")
        try:
            await db.businesses.drop_indexes()
            print("✅ Dropped businesses indexes")
        except Exception as e:
            print(f"⚠️  Could not drop businesses indexes: {e}")
        
        try:
            await db.users.drop_indexes()
            print("✅ Dropped users indexes")
        except Exception as e:
            print(f"⚠️  Could not drop users indexes: {e}")
        
        print("✅ Database cleanup completed!")
        print("🚀 You can now restart the backend server")
        
        client.close()
        
    except Exception as e:
        print(f"❌ Error fixing database: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = asyncio.run(fix_database_indexes())
    if success:
        print("\n🎉 Database fixed successfully!")
        print("Run './start.sh' or 'python3 run_backend.py' to start the server")
    else:
        print("\n💥 Failed to fix database")
        sys.exit(1)