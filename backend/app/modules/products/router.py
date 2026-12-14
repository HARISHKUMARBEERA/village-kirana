from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from app.core.database import database
from app.modules.auth.router import require_admin

router = APIRouter(prefix="/products", tags=["Products"])

class ProductInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)
    category_id: str
    price_paise: int = Field(gt=0)
    unit: str = Field(min_length=1, max_length=30)
    image_urls: list[str] = []
    active: bool = True

class ProductResponse(ProductInput):
    id: str
    created_at: datetime
    updated_at: datetime

def view(doc: dict) -> ProductResponse:
    return ProductResponse(id=str(doc["_id"]), name=doc["name"], description=doc.get("description", ""), category_id=str(doc["category_id"]), price_paise=doc["price_paise"], unit=doc["unit"], image_urls=doc.get("image_urls", []), active=doc.get("active", True), created_at=doc["created_at"], updated_at=doc["updated_at"])

@router.get("", response_model=list[ProductResponse])
async def list_products(search: str | None = Query(default=None), category_id: str | None = None, active: bool = True) -> list[ProductResponse]:
    query: dict = {"active": active}
    if category_id:
        if not ObjectId.is_valid(category_id): raise HTTPException(400, "Invalid category ID")
        query["category_id"] = ObjectId(category_id)
    if search: query["$text"] = {"$search": search}
    return [view(doc) async for doc in database.products.find(query).sort("name", 1)]

@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: str) -> ProductResponse:
    if not ObjectId.is_valid(product_id): raise HTTPException(400, "Invalid product ID")
    doc = await database.products.find_one({"_id": ObjectId(product_id)})
    if doc is None: raise HTTPException(404, "Product not found")
    return view(doc)

@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
async def create_product(payload: ProductInput) -> ProductResponse:
    if not ObjectId.is_valid(payload.category_id): raise HTTPException(400, "Invalid category ID")
    if not await database.categories.find_one({"_id": ObjectId(payload.category_id), "active": True}): raise HTTPException(400, "Active category not found")
    now = datetime.now(timezone.utc); doc = {**payload.model_dump(), "category_id": ObjectId(payload.category_id), "created_at": now, "updated_at": now}
    result = await database.products.insert_one(doc); doc["_id"] = result.inserted_id
    await database.inventory.update_one(
        {"product_id": result.inserted_id},
        {"$setOnInsert": {"product_id": result.inserted_id, "quantity_available": 0, "low_stock_threshold": 5, "updated_at": now}},
        upsert=True,
    )
    return view(doc)

@router.put("/{product_id}", response_model=ProductResponse, dependencies=[Depends(require_admin)])
async def update_product(product_id: str, payload: ProductInput) -> ProductResponse:
    if not ObjectId.is_valid(product_id) or not ObjectId.is_valid(payload.category_id): raise HTTPException(400, "Invalid ID")
    now = datetime.now(timezone.utc); values = {**payload.model_dump(), "category_id": ObjectId(payload.category_id), "updated_at": now}
    result = await database.products.find_one_and_update({"_id": ObjectId(product_id)}, {"$set": values}, return_document=True)
    if result is None: raise HTTPException(404, "Product not found")
    return view(result)

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
async def delete_product(product_id: str) -> None:
    if not ObjectId.is_valid(product_id): raise HTTPException(400, "Invalid product ID")
    result = await database.products.delete_one({"_id": ObjectId(product_id)})
    if result.deleted_count == 0: raise HTTPException(404, "Product not found")
