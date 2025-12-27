#!/bin/bash
echo "🗑️  Resetting database..."

cd backend
source venv/bin/activate

python3 -c "
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from config import settings

async def reset_db():
    client = AsyncIOMotorClient(settings.mongodb_url)
    db = client[settings.database_name]
    
    collections = await db.list_collection_names()
    print(f'Found {len(collections)} collections')
    
    for collection_name in collections:
        await db[collection_name].drop()
        print(f'Dropped: {collection_name}')
    
    client.close()
    print('✅ Database reset completed!')

asyncio.run(reset_db())
"

cd ..
echo "🎉 Database reset completed!"