from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.core.database import database
from app.modules.auth.router import current_user, require_admin

router=APIRouter(prefix="/delivery",tags=["Delivery"])
def normalize(value):
    if isinstance(value,ObjectId): return str(value)
    if isinstance(value,dict): return {k:normalize(v) for k,v in value.items()}
    if isinstance(value,list): return [normalize(v) for v in value]
    return value
class StatusUpdate(BaseModel): status:str
async def require_delivery(user=Depends(current_user)):
    if user.role not in {"delivery","admin"}: raise HTTPException(403,"Delivery access required")
    return user
@router.get("/orders")
async def assigned_orders(user=Depends(require_delivery)):
    query={} if user.role=="admin" else {"delivery_partner_id":ObjectId(user.id)}
    result=[]
    async for order in database.orders.find(query).sort("created_at",-1):
        order["id"]=str(order.pop("_id")); result.append(normalize(order))
    return result
@router.patch("/orders/{order_id}/status")
async def update_status(order_id:str,payload:StatusUpdate,user=Depends(require_delivery)):
    allowed={"assigned","picked_up","out_for_delivery","delivered","cancelled"}
    if payload.status not in allowed: raise HTTPException(400,"Invalid delivery status")
    query={"_id":ObjectId(order_id)} if ObjectId.is_valid(order_id) else {"_id":None}
    if user.role!="admin": query["delivery_partner_id"]=ObjectId(user.id)
    update={"$set":{"status":payload.status}}
    result=await database.orders.find_one_and_update(query,update,return_document=True)
    if result is None: raise HTTPException(404,"Assigned order not found")
    result["id"]=str(result.pop("_id")); return normalize(result)
@router.patch("/orders/{order_id}/assign/{partner_id}",dependencies=[Depends(require_admin)])
async def assign_order(order_id:str,partner_id:str):
    if not ObjectId.is_valid(order_id) or not ObjectId.is_valid(partner_id): raise HTTPException(400,"Invalid ID")
    result=await database.orders.find_one_and_update({"_id":ObjectId(order_id)},{"$set":{"delivery_partner_id":ObjectId(partner_id),"status":"assigned"}},return_document=True)
    if result is None: raise HTTPException(404,"Order not found")
    return {"id":str(result["_id"]),"status":result["status"]}
