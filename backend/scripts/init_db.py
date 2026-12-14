"""Create the MongoDB indexes required by the API."""
import asyncio
from datetime import datetime, timezone

from app.core.database import client, database
from app.core.config import get_settings
from app.core.security import hash_password


async def initialize() -> None:
    await database.users.create_index("email", unique=True)
    await database.products.create_index([("name", "text"), ("description", "text")])
    await database.products.create_index("category_id")
    await database.categories.create_index("slug", unique=True)
    await database.inventory.create_index("product_id", unique=True)
    await database.carts.create_index("customer_id", unique=True)
    await database.orders.create_index([("customer_id", 1), ("created_at", -1)])
    async for product in database.products.find({}, {"_id": 1}):
        await database.inventory.update_one(
            {"product_id": product["_id"]},
            {"$setOnInsert": {"product_id": product["_id"], "quantity_available": 0, "low_stock_threshold": 5, "updated_at": datetime.now(timezone.utc)}},
            upsert=True,
        )
    await database.orders.create_index([("customer_id", 1), ("created_at", -1)])
    await database.orders.create_index([("delivery_partner_id", 1), ("status", 1)])
    settings = get_settings()
    admin_email = settings.admin_email.strip().lower()
    admin_password = settings.admin_password
    if admin_email and admin_password:
        if len(admin_password) < 8:
            raise ValueError("ADMIN_PASSWORD must contain at least 8 characters")
        await database.users.update_one(
            {"email": admin_email},
            {"$set": {"name": "Store Admin", "role": "admin"}, "$setOnInsert": {"email": admin_email, "password_hash": hash_password(admin_password), "created_at": datetime.now(timezone.utc)}},
            upsert=True,
        )
        print(f"Admin account ensured for {admin_email}.")
    delivery_email = settings.delivery_email.strip().lower()
    delivery_password = settings.delivery_password
    if delivery_email and delivery_password:
        if len(delivery_password) < 8:
            raise ValueError("DELIVERY_PASSWORD must contain at least 8 characters")
        await database.users.update_one({"email": delivery_email}, {"$set": {"name": "Delivery Partner", "role": "delivery"}, "$setOnInsert": {"email": delivery_email, "password_hash": hash_password(delivery_password), "created_at": datetime.now(timezone.utc)}}, upsert=True)
        print(f"Delivery account ensured for {delivery_email}.")
    print("Database indexes created.")
    client.close()


if __name__ == "__main__":
    asyncio.run(initialize())
