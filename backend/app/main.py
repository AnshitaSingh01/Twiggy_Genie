from fastapi import FastAPI
from .api import auth

app = FastAPI(title="Twiggy Commerce API")
app.include_router(auth.router)

@app.get("/health")
def health():
    return {"ok": True}
