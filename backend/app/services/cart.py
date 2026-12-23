from ..db import connect
from .errors import ShopError
from .guardrails import dish_violations, eta_minutes, is_open_now

def _lock(conn, user_id):
    conn.execute("INSERT INTO carts (user_id) VALUES (%s) ON CONFLICT DO NOTHING", (user_id,))
    return conn.execute("SELECT * FROM carts WHERE user_id = %s FOR UPDATE", (user_id,)).fetchone()

def _view(conn, user):
    items = conn.execute(
        "SELECT d.*, c.quantity FROM cart_items c JOIN dishes d ON d.id = c.dish_id "
        "WHERE c.user_id = %s ORDER BY d.id", (user["id"],)).fetchall()
    cart = conn.execute("SELECT * FROM carts WHERE user_id = %s", (user["id"],)).fetchone()
    total = sum(d["price"] * d["quantity"] for d in items)
    out = {"restaurant": None, "items": [], "total": total, "eta_minutes": None,
           "over_budget": bool(user["budget"]) and total > user["budget"],
           "version": cart["version"] if cart else 0}
    if not items:
        return out
    r = conn.execute("SELECT * FROM restaurants WHERE id = %s", (cart["restaurant_id"],)).fetchone()
    out["restaurant"] = {"id": r["id"], "name": r["name"], "open_now": is_open_now(r)}
    out["eta_minutes"] = eta_minutes(max(d["prep_minutes"] for d in items), user, r)
    out["items"] = [{"dish_id": d["id"], "name": d["name"], "quantity": d["quantity"],
                     "price": d["price"], "line_total": d["price"] * d["quantity"],
                     "violations": dish_violations(user, d)} for d in items]
    return out

def view(user):
    with connect() as conn:
        return _view(conn, user)

def set_quantity(user, dish_id, quantity, add=False, replace_cart=False):
    """add=True increases the quantity. quantity=0 with add=False removes the dish."""
    if quantity < 0 or (add and quantity == 0) or quantity > 20:
        raise ShopError("BAD_QUANTITY", "Quantity must be between 1 and 20", 422)
    with connect() as conn:
        cart = _lock(conn, user["id"])
        row = conn.execute("SELECT quantity FROM cart_items WHERE user_id=%s AND dish_id=%s",
                           (user["id"], dish_id)).fetchone()
        new = quantity + (row["quantity"] if row and add else 0)
        if new > 20:
            raise ShopError("BAD_QUANTITY", "Maximum 20 of one dish", 422)
        if new == 0:
            conn.execute("DELETE FROM cart_items WHERE user_id=%s AND dish_id=%s", (user["id"], dish_id))
        else:
            d = conn.execute("SELECT * FROM dishes WHERE id = %s", (dish_id,)).fetchone()
            if not d:
                raise ShopError("NOT_FOUND", "Dish not found", 404)
            r = conn.execute("SELECT * FROM restaurants WHERE id=%s", (d["restaurant_id"],)).fetchone()
            if r["city"] != user["city"]:
                raise ShopError("OUT_OF_CITY", "Restaurant does not deliver to your city")
            if not is_open_now(r):
                raise ShopError("RESTAURANT_CLOSED", "Restaurant is closed")
            problems = dish_violations(user, d)
            if problems:
                raise ShopError(problems[0], "Dish conflicts with your diet or allergens")
            if cart["restaurant_id"] != r["id"]:
                has_items = conn.execute("SELECT 1 FROM cart_items WHERE user_id=%s LIMIT 1",
                                         (user["id"],)).fetchone()
                if has_items and not replace_cart:
                    raise ShopError("DIFFERENT_RESTAURANT", "Cart has items from another restaurant")
                conn.execute("DELETE FROM cart_items WHERE user_id=%s", (user["id"],))
                conn.execute("UPDATE carts SET restaurant_id=%s WHERE user_id=%s", (r["id"], user["id"]))
            conn.execute(
                "INSERT INTO cart_items (user_id, dish_id, quantity) VALUES (%s,%s,%s) "
                "ON CONFLICT (user_id, dish_id) DO UPDATE SET quantity = EXCLUDED.quantity",
                (user["id"], dish_id, new))
        conn.execute("UPDATE carts SET version = version + 1 WHERE user_id=%s", (user["id"],))
        return _view(conn, user)
