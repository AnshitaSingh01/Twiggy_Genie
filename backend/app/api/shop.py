from fastapi import APIRouter, Depends
from pydantic import BaseModel
from ..auth import current_user
from ..services import cart, catalog

router = APIRouter(prefix="/api")

class Item(BaseModel):
    dish_id: str
    quantity: int = 1
    replace_cart: bool = False

@router.get("/restaurants")
def restaurants(cuisine: str | None = None, veg: bool | None = None, max_price: int | None = None,
                min_rating: float | None = None, max_eta: int | None = None,
                min_spice: int | None = None, dish_name: str | None = None,
                limit: int = 10, user=Depends(current_user)):
    return catalog.search(user, cuisine, veg, max_price, min_rating, max_eta, min_spice, dish_name, limit)

@router.get("/restaurants/{restaurant_id}/menu")
def menu(restaurant_id: str, user=Depends(current_user)):
    return catalog.menu(user, restaurant_id)

@router.get("/cart")
def view_cart(user=Depends(current_user)):
    return cart.view(user)

@router.post("/cart/items")
def add_item(item: Item, user=Depends(current_user)):
    return cart.set_quantity(user, item.dish_id, item.quantity, add=True, replace_cart=item.replace_cart)

@router.put("/cart/items")
def update_item(item: Item, user=Depends(current_user)):
    return cart.set_quantity(user, item.dish_id, item.quantity, replace_cart=item.replace_cart)
