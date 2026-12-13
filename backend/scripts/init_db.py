"""Create the MongoDB indexes required by the API."""
import asyncio

from app.core.database import client, database


async def initialize() -> None:
    await database.users.create_index("email", unique=True)
    await database.products.create_index([("name", "text"), ("description", "text")])
    await database.products.create_index("category_id")
    await database.categories.create_index("slug", unique=True)
    await database.orders.create_index([("customer_id", 1), ("created_at", -1)])
    await database.orders.create_index([("delivery_partner_id", 1), ("status", 1)])
    print("Database indexes created.")
    client.close()


if __name__ == "__main__":
    asyncio.run(initialize())
