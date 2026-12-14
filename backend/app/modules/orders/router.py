from datetime import datetime,timezone
from bson import ObjectId
from fastapi import APIRouter,Depends,HTTPException,status
from pydantic import BaseModel
from app.core.database import database
from app.modules.auth.router import current_user, require_admin
router=APIRouter(prefix="/orders",tags=["Orders"])
def normalize(value):
    if isinstance(value,ObjectId): return str(value)
    if isinstance(value,dict): return {k:normalize(v) for k,v in value.items()}
    if isinstance(value,list): return [normalize(v) for v in value]
    return value
class Checkout(BaseModel): address_id:str
@router.post("/checkout",status_code=201)
async def checkout(payload:Checkout,user=Depends(current_user)):
    uid=ObjectId(user.id); cart=await database.carts.find_one({"customer_id":uid}); items=(cart or {}).get("items",[])
    if not items: raise HTTPException(400,"Cart is empty")
    profile=await database.users.find_one({"_id":uid},{"addresses":1}); address=next((a for a in profile.get("addresses",[]) if a.get("id")==payload.address_id),None) if profile else None
    if not address: raise HTTPException(400,"Delivery address not found")
    snapshots=[]; total=0
    for item in items:
        product=await database.products.find_one({"_id":item["product_id"],"active":True}); stock=await database.inventory.find_one({"product_id":item["product_id"]})
        if not product or not stock or stock["quantity_available"]<item["quantity"]: raise HTTPException(409,f"Insufficient stock for {product['name'] if product else 'product'}")
        await database.inventory.update_one({"product_id":item["product_id"],"quantity_available":{"$gte":item["quantity"]}},{"$inc":{"quantity_available":-item["quantity"]}})
        line=product["price_paise"]*item["quantity"]; total+=line; snapshots.append({"product_id":str(item["product_id"]),"name":product["name"],"quantity":item["quantity"],"price_paise":product["price_paise"]})
    now=datetime.now(timezone.utc); order={"customer_id":uid,"items":snapshots,"delivery_address":address,"subtotal_paise":total,"delivery_fee_paise":0,"total_paise":total,"payment_method":"cod","payment_status":"pending","status":"placed","created_at":now,"updated_at":now}
    result=await database.orders.insert_one(order); await database.carts.update_one({"customer_id":uid},{"$set":{"items":[],"updated_at":now}}); order["id"]=str(result.inserted_id); order.pop("_id",None); order["customer_id"]=str(uid); return order
@router.get("")
async def list_orders(user=Depends(current_user)):
    return [{**o,"id":str(o.pop("_id")),"customer_id":str(o["customer_id"])} async for o in database.orders.find({"customer_id":ObjectId(user.id)}).sort("created_at",-1)]

@router.get("/admin/all")
async def list_all_orders(_: object = Depends(require_admin)):
    result=[]
    async for order in database.orders.find().sort("created_at",-1):
        order["id"]=str(order.pop("_id")); result.append(normalize(order))
    return result
