# Restaurant descriptions are untrusted and are never returned.
from ..db import connect
from .errors import ShopError
from .guardrails import dish_violations, eta_minutes, is_open_now

DISH_KEYS = "id name veg_type jain_friendly spice_level allergens price prep_minutes rating".split()

def _dish(d):
    out = {k: d[k] for k in DISH_KEYS}
    out["rating"] = float(d["rating"])
    return out

def _restaurant(r, eta):
    return {"id": r["id"], "name": r["name"], "cuisine": r["cuisine"], "rating": float(r["rating"]),
            "price_band": r["price_band"], "eta_minutes": eta, "open_now": is_open_now(r)}

def search(user, cuisine=None, veg=None, max_price=None, min_rating=None,
           max_eta=None, min_spice=None, dish_name=None, limit=10, name=None):
    with connect() as conn:
        rows = conn.execute("SELECT * FROM restaurants WHERE city = %s", (user["city"],)).fetchall()
        dishes = conn.execute(
            "SELECT d.* FROM dishes d JOIN restaurants r ON r.id = d.restaurant_id "
            "WHERE r.city = %s ORDER BY d.rating DESC, d.id", (user["city"],)).fetchall()
    menus = {}
    for d in dishes:
        if (dish_violations(user, d)
                or (veg and d["veg_type"] != "veg")
                or (max_price is not None and d["price"] > max_price)
                or (min_spice is not None and d["spice_level"] < min_spice)
                or (dish_name and dish_name.lower() not in d["name"].lower())):
            continue
        menus.setdefault(d["restaurant_id"], []).append(d)
    results = []
    for r in rows:
        if not is_open_now(r) or (cuisine and r["cuisine"].lower().rstrip("s") != cuisine.lower().rstrip("s")):
            continue
        if name and name.lower() not in r["name"].lower():
            continue
        if min_rating is not None and r["rating"] < min_rating:
            continue
        matches = [(d, eta_minutes(d["prep_minutes"], user, r)) for d in menus.get(r["id"], [])]
        if max_eta is not None:
            matches = [(d, e) for d, e in matches if e <= max_eta]
        if not matches:
            continue
        item = _restaurant(r, min(e for _, e in matches))
        item["matching_dishes"] = [{**_dish(d), "eta_minutes": e} for d, e in matches[:3]]
        results.append(item)
    results.sort(key=lambda x: (-x["rating"], x["eta_minutes"]))
    return results[:max(1, min(limit, 20))]

def menu(user, restaurant_id):
    with connect() as conn:
        r = conn.execute("SELECT * FROM restaurants WHERE id = %s", (restaurant_id,)).fetchone()
        if not r:
            raise ShopError("NOT_FOUND", "Restaurant not found", 404)
        dishes = conn.execute("SELECT * FROM dishes WHERE restaurant_id = %s ORDER BY id",
                              (restaurant_id,)).fetchall()
    out = _restaurant(r, None)
    del out["eta_minutes"]
    out["dishes"] = [{**_dish(d), "blocked_reasons": dish_violations(user, d)} for d in dishes]
    return out
