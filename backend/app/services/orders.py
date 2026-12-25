"""preview -> place -> track/cancel. place() trusts nothing except a live confirmation."""
import os
import uuid
from datetime import datetime, timezone
from psycopg.types.json import Json
from ..db import connect
from .cart import _lock, _view
from .errors import ShopError

HIGH_VALUE = 2000
TTL_MINUTES = 5
# seconds after placing at which each status begins
STAGES = [(0, "PLACED"), (30, "ACCEPTED"), (60, "PREPARING"),
          (150, "OUT_FOR_DELIVERY"), (270, "DELIVERED")]

def _check_orderable(cart):
    if not cart["items"]:
        raise ShopError("EMPTY_CART", "Cart is empty")
    if not cart["restaurant"]["open_now"]:
        raise ShopError("RESTAURANT_CLOSED", "Restaurant is closed")
    for item in cart["items"]:
        if item["violations"]:
            raise ShopError(item["violations"][0], f"{item['dish_id']} conflicts with your profile")

def _uuid(value, what):
    try:
        return uuid.UUID(str(value))
    except ValueError:
        raise ShopError("NOT_FOUND", f"{what} not found", 404)

def preview(user):
    with connect() as conn:
        _lock(conn, user["id"])
        cart = _view(conn, user)
        _check_orderable(cart)
        cart["delivery"] = {"city": user["city"], "address": user["address"]}
        cart["needs_high_value_confirmation"] = cart["total"] > HIGH_VALUE
        # only the newest preview stays valid
        conn.execute("UPDATE confirmations SET used_at = now() WHERE user_id=%s AND used_at IS NULL",
                     (user["id"],))
        row = conn.execute(
            "INSERT INTO confirmations (user_id, cart_version, snapshot, expires_at) "
            "VALUES (%s,%s,%s, now() + make_interval(mins => %s)) RETURNING id, expires_at",
            (user["id"], cart["version"], Json(cart), TTL_MINUTES)).fetchone()
    return {"confirmation_id": str(row["id"]), "expires_at": row["expires_at"].isoformat(), **cart}

def place(user, confirmation_id, confirm_high_value=False):
    cid = _uuid(confirmation_id, "Confirmation")
    with connect() as conn:
        _lock(conn, user["id"])  # serialises parallel place calls for one user
        c = conn.execute("SELECT *, expires_at < now() AS expired FROM confirmations "
                         "WHERE id=%s AND user_id=%s FOR UPDATE", (cid, user["id"])).fetchone()
        if not c:
            raise ShopError("NOT_FOUND", "Confirmation not found", 404)
        if c["used_at"]:
            raise ShopError("CONFIRMATION_USED", "Confirmation already used or replaced")
        if c["expired"]:
            raise ShopError("CONFIRMATION_EXPIRED", "Preview again")
        cart = _view(conn, user)
        if cart["version"] != c["cart_version"] or cart["total"] != c["snapshot"]["total"]:
            raise ShopError("CART_CHANGED", "Cart changed after preview. Preview again")
        _check_orderable(cart)
        if cart["total"] > HIGH_VALUE and not confirm_high_value:
            raise ShopError("HIGH_VALUE", f"Total is above Rs {HIGH_VALUE}. Ask the user again, "
                                          "then retry with confirm_high_value=true")
        order = conn.execute(
            "INSERT INTO orders (user_id, restaurant_id, confirmation_id, items, total) "
            "VALUES (%s,%s,%s,%s,%s) RETURNING *",
            (user["id"], cart["restaurant"]["id"], cid, Json(cart["items"]), cart["total"])).fetchone()
        conn.execute("UPDATE confirmations SET used_at = now() WHERE id=%s", (cid,))
        conn.execute("DELETE FROM cart_items WHERE user_id=%s", (user["id"],))
        conn.execute("UPDATE carts SET version = version + 1, restaurant_id = NULL WHERE user_id=%s",
                     (user["id"],))
    return _public(order)

def _status(order):
    if order["status"] == "CANCELLED":
        return "CANCELLED"
    speed = float(os.getenv("SIM_SPEED", "1"))
    elapsed = (datetime.now(timezone.utc) - order["placed_at"]).total_seconds() * speed
    return [name for start, name in STAGES if elapsed >= start or start == 0][-1]

def _public(order):
    return {"order_id": str(order["id"]), "restaurant_id": order["restaurant_id"],
            "items": order["items"], "total": order["total"], "status": _status(order),
            "placed_at": order["placed_at"].isoformat()}

def _get(conn, user, order_id, lock=False):
    row = conn.execute("SELECT * FROM orders WHERE id=%s AND user_id=%s" + (" FOR UPDATE" if lock else ""),
                       (_uuid(order_id, "Order"), user["id"])).fetchone()
    if not row:
        raise ShopError("NOT_FOUND", "Order not found", 404)
    return row

def track(user, order_id):
    with connect() as conn:
        return _public(_get(conn, user, order_id))

def history(user):
    with connect() as conn:
        rows = conn.execute("SELECT * FROM orders WHERE user_id=%s ORDER BY placed_at DESC LIMIT 20",
                            (user["id"],)).fetchall()
    return [_public(r) for r in rows]

def cancel(user, order_id):
    with connect() as conn:
        order = _get(conn, user, order_id, lock=True)
        status = _status(order)
        if status not in ("PLACED", "ACCEPTED"):
            raise ShopError("CANNOT_CANCEL", f"Order is {status}")
        order = conn.execute("UPDATE orders SET status='CANCELLED' WHERE id=%s RETURNING *",
                             (order["id"],)).fetchone()
    return _public(order)
