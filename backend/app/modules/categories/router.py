from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from app.core.database import database
from app.modules.auth.router import require_admin

router = APIRouter(prefix="/categories", tags=["Categories"])

class CategoryInput(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    description: str = Field(default="", max_length=300)
    active: bool = True

class CategoryResponse(CategoryInput):
    id: str
    slug: str
    created_at: datetime
    updated_at: datetime

def view(doc: dict) -> CategoryResponse:
    return CategoryResponse(id=str(doc["_id"]), name=doc["name"], slug=doc["slug"], description=doc.get("description", ""), active=doc.get("active", True), created_at=doc["created_at"], updated_at=doc["updated_at"])

@router.get("", response_model=list[CategoryResponse])
async def list_categories() -> list[CategoryResponse]:
    return [view(doc) async for doc in database.categories.find().sort("name", 1)]

@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
async def create_category(payload: CategoryInput) -> CategoryResponse:
    now = datetime.now(timezone.utc); slug = "-".join(payload.name.lower().split())
    doc = {**payload.model_dump(), "slug": slug, "created_at": now, "updated_at": now}
    try: result = await database.categories.insert_one(doc)
    except DuplicateKeyError: raise HTTPException(409, "A category with this name already exists")
    doc["_id"] = result.inserted_id
    return view(doc)

@router.put("/{category_id}", response_model=CategoryResponse, dependencies=[Depends(require_admin)])
async def update_category(category_id: str, payload: CategoryInput) -> CategoryResponse:
    if not ObjectId.is_valid(category_id): raise HTTPException(400, "Invalid category ID")
    now = datetime.now(timezone.utc); slug = "-".join(payload.name.lower().split())
    result = await database.categories.find_one_and_update({"_id": ObjectId(category_id)}, {"$set": {**payload.model_dump(), "slug": slug, "updated_at": now}}, return_document=True)
    if result is None: raise HTTPException(404, "Category not found")
    return view(result)

@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_admin)])
async def delete_category(category_id: str) -> None:
    if not ObjectId.is_valid(category_id): raise HTTPException(400, "Invalid category ID")
    result = await database.categories.delete_one({"_id": ObjectId(category_id)})
    if result.deleted_count == 0: raise HTTPException(404, "Category not found")
