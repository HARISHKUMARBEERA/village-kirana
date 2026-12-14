from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.database import database
from app.modules.auth.router import require_admin

router = APIRouter(prefix="/inventory", tags=["Inventory"])

class StockUpdate(BaseModel):
    quantity_available: int = Field(ge=0)
    low_stock_threshold: int = Field(ge=0)

def view(doc: dict) -> dict:
    return {"id": str(doc["_id"]), "product_id": str(doc["product_id"]), "quantity_available": doc["quantity_available"], "low_stock_threshold": doc["low_stock_threshold"], "low_stock": doc["quantity_available"] <= doc["low_stock_threshold"], "updated_at": doc["updated_at"]}

@router.get("", response_model=list[dict])
async def list_inventory(_: object = Depends(require_admin)) -> list[dict]:
    return [view(doc) async for doc in database.inventory.find().sort("updated_at", -1)]

@router.put("/{product_id}", response_model=dict, dependencies=[Depends(require_admin)])
async def update_inventory(product_id: str, payload: StockUpdate) -> dict:
    if not ObjectId.is_valid(product_id): raise HTTPException(400, "Invalid product ID")
    if not await database.products.find_one({"_id": ObjectId(product_id)}): raise HTTPException(404, "Product not found")
    now = datetime.now(timezone.utc)
    doc = await database.inventory.find_one_and_update({"product_id": ObjectId(product_id)}, {"$set": {**payload.model_dump(), "updated_at": now}, "$setOnInsert": {"product_id": ObjectId(product_id)}}, upsert=True, return_document=True)
    return view(doc)

