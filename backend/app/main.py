from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from .api import auth, orders, shop
from .mcp.server import BearerAuth, mcp
from .services.errors import ShopError

mcp_app = mcp.streamable_http_app()  # serves the /mcp route

@asynccontextmanager
async def lifespan(_):
    async with mcp.session_manager.run():
        yield

app = FastAPI(title="Twiggy Commerce API", lifespan=lifespan)
app.include_router(auth.router)
app.include_router(shop.router)
app.include_router(orders.router)

@app.exception_handler(ShopError)
def shop_error(_, e: ShopError):
    return JSONResponse({"error": e.code, "message": e.message}, status_code=e.status)

@app.get("/health")
def health():
    return {"ok": True}

app.mount("/", BearerAuth(mcp_app))  # keep last: it catches every other path
