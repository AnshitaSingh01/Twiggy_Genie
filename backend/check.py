import os
os.environ["TEST_TIME"] = "13:00"
from app.services import catalog

def names(city, **filters):
    allergens = filters.pop("allergens", [])
    diet = filters.pop("diet")
    user = {"city": city, "diet": diet, "allergens": allergens, "lat": 17.4, "lng": 78.4}
    found = catalog.search(user, limit=20, **filters)
    return sorted({(d["name"], d["price"]) for r in found for d in r["matching_dishes"]})

print("#29:", names("Pune", diet="nonveg", dish_name="biryani"))
print("#34:", names("Hyderabad", diet="veg", allergens=["tree_nut"], max_price=150))
