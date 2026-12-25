import asyncio
import os
import httpx
from .. import config  # loads .env before MODEL is read

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

async def generate(system, contents, declarations):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents,
            "tools": [{"functionDeclarations": declarations}]}
    async with httpx.AsyncClient(timeout=60) as client:
        for attempt in range(5):
            r = await client.post(url, json=body, headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
            if r.status_code not in (429, 500, 503) or attempt == 4:
                break
            await asyncio.sleep(5 * 2 ** attempt)
    if r.status_code != 200:
        raise RuntimeError(f"Gemini {r.status_code}: {r.text[:300]}")
    return r.json()
