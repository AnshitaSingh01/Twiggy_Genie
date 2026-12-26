"""No database or model needed:  pip install pytest && python -m pytest"""
import asyncio
import os

os.environ.setdefault("DATABASE_URL", "postgresql://unused")
os.environ.setdefault("JWT_SECRET", "test-secret-test-secret-test-secret")

from app.agent import loop
from app.services.guardrails import diet_allows, dish_violations, is_open_now

def dish(veg_type="veg", jain=False, allergens=()):
    return {"veg_type": veg_type, "jain_friendly": jain, "allergens": list(allergens)}

def test_diets():
    assert not diet_allows("veg", dish("egg"))
    assert not diet_allows("jain", dish("veg", jain=False))
    assert diet_allows("eggetarian", dish("egg"))
    assert not diet_allows("eggetarian", dish("nonveg"))

def test_allergen_is_blocked():
    user = {"diet": "veg", "allergens": ["peanut"]}
    assert dish_violations(user, dish(allergens=["peanut"])) == ["ALLERGEN_VIOLATION"]

def test_closed_and_overnight(monkeypatch):
    night = {"is_open": True, "open_hours": "18:00-02:00"}
    for clock, expected in [("01:00", True), ("12:00", False), ("23:00", True)]:
        monkeypatch.setenv("TEST_TIME", clock)
        assert is_open_now(night) is expected
    assert not is_open_now({"is_open": False, "open_hours": "00:00-23:59"})

def test_above_2000_needs_two_yes(monkeypatch):
    calls = []
    async def fake_call(name, args):
        calls.append((name, args))
        return {"order_id": "o1", "total": 2500}
    monkeypatch.setattr(loop, "call", fake_call)
    loop.sessions["u"]["pending"] = {"confirmation_id": "c", "total": 2500,
                                     "needs_high_value_confirmation": True}
    async def say(text):
        return [e async for e in loop.run_turn({"id": "u"}, text)]
    asyncio.run(say("yes"))
    assert calls == []
    asyncio.run(say("yes"))
    assert calls == [("place_order", {"confirmation_id": "c", "confirm_high_value": True})]

def test_yes_phrases():
    for text in ["yes", "yes place the order", "Yes, place it.", "haan order kar do", "confirm", "yes place this order"]:
        assert loop.YES.fullmatch(text), text
    for text in ["no", "ok", "yes but make it two", "order a pizza", "don't place it", "yes play this order"]:
        assert not loop.YES.fullmatch(text), text

def test_model_cannot_claim_an_order(monkeypatch):
    async def fake_model(*_):
        return {"candidates": [{"content": {"role": "model", "parts": [{"text": "Order placed. ID: x"}]}}]}
    async def fake_call(name, args):
        return {"error": "EMPTY_CART"}
    async def no_tools():
        return []
    monkeypatch.setattr(loop.llm, "generate", fake_model)
    monkeypatch.setattr(loop, "call", fake_call)
    monkeypatch.setattr(loop, "declarations", no_tools)
    user = {"id": "v", "diet": "veg", "allergens": [], "city": "Pune", "budget": None}
    async def say():
        return [e async for e in loop.run_turn(user, "book it now")]
    assert asyncio.run(say())[-1]["text"].startswith("No order has been placed")
