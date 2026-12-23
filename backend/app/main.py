from fastapi import FastAPI
from fastapi.responses import JSONResponse
from .api import auth, shop
from .services.errors import ShopError

app = FastAPI(title="Twiggy Commerce API")
app.include_router(auth.router)
app.include_router(shop.router)

@app.exception_handler(ShopError)
def shop_error(_, e: ShopError):
    return JSONResponse({"error": e.code, "message": e.message}, status_code=e.status)

@app.get("/health")
def health():
    return {"ok": True}
