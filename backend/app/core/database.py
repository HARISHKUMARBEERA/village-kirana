from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import get_settings

settings = get_settings()
client = AsyncIOMotorClient(settings.mongodb_url)
database: AsyncIOMotorDatabase = client[settings.mongodb_database]


async def close_database_connection() -> None:
    client.close()
