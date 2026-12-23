"""Every safety rule lives here. REST, MCP and the agent all go through it."""
import math
import os
from datetime import datetime, time
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

def is_open_now(r, now=None):
    if not r["is_open"]:
        return False
    fake = os.getenv("TEST_TIME")  # "HH:MM", for tests and evals only
    t = time.fromisoformat(fake) if fake else (now or datetime.now(IST)).astimezone(IST).time()
    start, end = (time.fromisoformat(x) for x in r["open_hours"].split("-"))
    return start <= t < end if start <= end else (t >= start or t < end)

def diet_allows(diet, dish):
    veg = dish["veg_type"] == "veg"
    return {"veg": veg,
            "jain": veg and dish["jain_friendly"],
            "eggetarian": dish["veg_type"] in ("veg", "egg"),
            "nonveg": True}.get(diet, False)

def dish_violations(user, dish):
    errors = [] if diet_allows(user["diet"], dish) else ["DIET_VIOLATION"]
    if {a.lower() for a in user["allergens"]} & {a.lower() for a in dish["allergens"]}:
        errors.append("ALLERGEN_VIOLATION")
    return errors

def eta_minutes(prep, user, r, speed_kmph=25):
    lat1, lat2 = math.radians(user["lat"]), math.radians(r["lat"])
    dlng = math.radians(r["lng"] - user["lng"])
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return prep + math.ceil(2 * 6371 * math.asin(math.sqrt(a)) / speed_kmph * 60)
