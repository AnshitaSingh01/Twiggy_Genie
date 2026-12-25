import json
import logging
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from ..agent.loop import run_turn
from ..auth import current_user
from ..services import cart

router = APIRouter(prefix="/api")

class Message(BaseModel):
    text: str = Field(min_length=1, max_length=1000)

def sse(event):
    return f"data: {json.dumps(event, default=str)}\n\n"

@router.post("/chat")
async def chat(body: Message, user=Depends(current_user)):
    async def stream():
        try:
            async for event in run_turn(user, body.text):
                yield sse(event)
                if event["type"] == "tool_result":
                    yield sse({"type": "cart", "cart": cart.view(user)})
        except Exception:
            logging.exception("chat failed")
            yield sse({"type": "message", "text": "Something went wrong. Please try again."})
        yield sse({"type": "done"})
    return StreamingResponse(stream(), media_type="text/event-stream")
