from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from .api import auth, chat, orders, shop
from .mcp.server import BearerAuth, mcp
from .services.errors import ShopError

mcp_app = mcp.streamable_http_app()  # serves the /mcp route

@asynccontextmanager
async def lifespan(_):
    async with mcp.session_manager.run():
        yield

app = FastAPI(title="Twiggy Commerce API", lifespan=lifespan)
# bearer tokens only, no cookies, so any origin is acceptable
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(auth.router)
app.include_router(shop.router)
app.include_router(orders.router)
app.include_router(chat.router)

@app.exception_handler(ShopError)
def shop_error(_, e: ShopError):
    return JSONResponse({"error": e.code, "message": e.message}, status_code=e.status)

@app.get("/health")
def health():
    return {"ok": True}

app.mount("/", BearerAuth(mcp_app))  # keep last: it catches every other path
