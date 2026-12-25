from fastapi import APIRouter, Depends
from pydantic import BaseModel
from ..auth import current_user
from ..services import orders

router = APIRouter(prefix="/api/orders")

class Place(BaseModel):
    confirmation_id: str
    confirm_high_value: bool = False

@router.post("/preview")
def preview(user=Depends(current_user)):
    return orders.preview(user)

@router.post("", status_code=201)
def place(body: Place, user=Depends(current_user)):
    return orders.place(user, body.confirmation_id, body.confirm_high_value)

@router.get("")
def history(user=Depends(current_user)):
    return orders.history(user)

@router.get("/{order_id}")
def track(order_id: str, user=Depends(current_user)):
    return orders.track(user, order_id)

@router.post("/{order_id}/cancel")
def cancel(order_id: str, user=Depends(current_user)):
    return orders.cancel(user, order_id)
