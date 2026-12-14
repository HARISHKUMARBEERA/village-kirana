from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.core.database import database
from app.modules.auth.router import current_user

router=APIRouter(prefix="/cart",tags=["Cart"])
class CartItem(BaseModel): product_id:str; quantity:int=Field(ge=1)
def oid(value):
    if not ObjectId.is_valid(value): raise HTTPException(400,"Invalid product ID")
    return ObjectId(value)
@router.get("")
async def get_cart(user=Depends(current_user)):
    cart=await database.carts.find_one({"customer_id":ObjectId(user.id)})
    return {"items":[{"product_id":str(i["product_id"]),"quantity":i["quantity"]} for i in (cart or {}).get("items",[])]}
@router.put("/items")
async def set_item(item:CartItem,user=Depends(current_user)):
    product=await database.products.find_one({"_id":oid(item.product_id),"active":True})
    if not product: raise HTTPException(404,"Product not found")
    cid=ObjectId(user.id); now=datetime.now(timezone.utc); cart=await database.carts.find_one({"customer_id":cid})
    items=(cart or {}).get("items",[]); items=[i for i in items if i["product_id"]!=product["_id"]]; items.append({"product_id":product["_id"],"quantity":item.quantity})
    await database.carts.update_one({"customer_id":cid},{"$set":{"items":items,"updated_at":now},"$setOnInsert":{"customer_id":cid}},upsert=True); return await get_cart(user)
@router.delete("/items/{product_id}")
async def remove_item(product_id:str,user=Depends(current_user)):
    cart=await database.carts.find_one({"customer_id":ObjectId(user.id)}); items=[i for i in (cart or {}).get("items",[]) if i["product_id"]!=oid(product_id)]
    await database.carts.update_one({"customer_id":ObjectId(user.id)},{"$set":{"items":items,"updated_at":datetime.now(timezone.utc)}}); return await get_cart(user)
