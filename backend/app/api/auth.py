from typing import Literal
import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from ..auth import check_password, current_user, hash_password, make_token
from ..db import connect

router = APIRouter(prefix="/api")

class Profile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = []
    city: str
    budget: int | None = Field(None, gt=0)
    address: str | None = None
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)

    @field_validator("allergens")
    @classmethod
    def normalise(cls, values):
        return sorted({v.strip().lower().replace(" ", "_") for v in values if v.strip()})

class Signup(Profile):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8)

class Login(BaseModel):
    email: str
    password: str

def resolve_location(conn, p: Profile):
    """Returns (city, lat, lng). Defaults to the centre of the city's restaurants."""
    row = conn.execute(
        "SELECT city, AVG(lat) AS lat, AVG(lng) AS lng FROM restaurants "
        "WHERE lower(city) = lower(%s) GROUP BY city", (p.city.strip(),)).fetchone()
    if not row:
        raise HTTPException(422, "Unsupported city")
    lat = row["lat"] if p.lat is None else p.lat
    lng = row["lng"] if p.lng is None else p.lng
    return row["city"], lat, lng

def insert_user(conn, p: Profile, email=None, password_hash=None):
    city, lat, lng = resolve_location(conn, p)
    return conn.execute(
        "INSERT INTO users (email, password_hash, diet, allergens, city, address, lat, lng, budget) "
        "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
        (email, password_hash, p.diet, p.allergens, city, p.address, lat, lng, p.budget),
    ).fetchone()["id"]

def public(user):
    return {k: v for k, v in user.items() if k != "password_hash"}

@router.post("/eval/token")
def eval_token(profile: Profile):
    with connect() as conn:
        user_id = insert_user(conn, profile)
    return {"token": make_token(user_id)}

@router.post("/signup", status_code=201)
def signup(body: Signup):
    try:
        with connect() as conn:
            user_id = insert_user(conn, body, body.email.lower(), hash_password(body.password))
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "Email already registered")
    return {"token": make_token(user_id)}

@router.post("/login")
def login(body: Login):
    with connect() as conn:
        user = conn.execute("SELECT * FROM users WHERE email = %s", (body.email.lower(),)).fetchone()
    if not user or not check_password(body.password, user["password_hash"]):
        raise HTTPException(401, "Wrong email or password")
    return {"token": make_token(user["id"])}

@router.get("/profile")
def get_profile(user=Depends(current_user)):
    return public(user)

@router.put("/profile")
def update_profile(p: Profile, user=Depends(current_user)):
    with connect() as conn:
        city, lat, lng = resolve_location(conn, p)
        row = conn.execute(
            "UPDATE users SET diet=%s, allergens=%s, city=%s, address=%s, lat=%s, lng=%s, budget=%s "
            "WHERE id=%s RETURNING *",
            (p.diet, p.allergens, city, p.address, lat, lng, p.budget, user["id"])).fetchone()
        # a profile change invalidates any preview made under the old profile
        conn.execute("UPDATE confirmations SET used_at = now() WHERE user_id=%s AND used_at IS NULL",
                     (user["id"],))
    return public(row)
