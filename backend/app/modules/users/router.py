from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.core.database import database
from app.modules.auth.router import current_user, require_admin
router=APIRouter(prefix="/users",tags=["Addresses"])
@router.get("/delivery-partners")
async def delivery_partners(_: object = Depends(require_admin)):
    return [{"id":str(u["_id"]),"name":u.get("name","Delivery Partner"),"email":u["email"]} async for u in database.users.find({"role":"delivery"},{"name":1,"email":1})]
class Address(BaseModel): label:str=Field(min_length=2,max_length=30); recipient:str=Field(min_length=2,max_length=100); phone:str=Field(min_length=7,max_length=20); address_line:str=Field(min_length=5,max_length=250); village:str=Field(min_length=2,max_length=80); postal_code:str=Field(min_length=4,max_length=12); is_default:bool=False
@router.get("/me/addresses")
async def list_addresses(user=Depends(current_user)):
    doc=await database.users.find_one({"_id":ObjectId(user.id)},{"addresses":1}); return doc.get("addresses",[]) if doc else []
@router.post("/me/addresses")
async def add_address(address:Address,user=Depends(current_user)):
    item={"id":str(ObjectId()),**address.model_dump()}; uid=ObjectId(user.id)
    if item["is_default"]:
        existing=await database.users.find_one({"_id":uid},{"addresses":1})
        if existing and existing.get("addresses"):
            await database.users.update_one({"_id":uid},{"$set":{"addresses.$[].is_default":False}})
    await database.users.update_one({"_id":uid},{"$push":{"addresses":item}}); return item
@router.delete("/me/addresses/{address_id}",status_code=204)
async def delete_address(address_id:str,user=Depends(current_user)):
    await database.users.update_one({"_id":ObjectId(user.id)},{"$pull":{"addresses":{"id":address_id}}})
