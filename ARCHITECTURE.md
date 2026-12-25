# Architecture

    React UI --HTTP/SSE--> FastAPI: /api/chat -> Genie (Gemini) -> MCP tools --.
    React UI --HTTP------> FastAPI: REST API -----------------------------------+--> services --> Postgres
    Claude / Cursor -----> FastAPI: /mcp (bearer) -> MCP tools ----------------'

All rules live in `app/services`, so no entry point can skip them. Genie calls the same MCP tool functions in process.

## Why the confirmation id lives in code
A model can be wrong or be talked into things. `preview_order` stores a snapshot tied to the user and cart version. `place_order` rejects ids that are unknown, another user's, expired (5 minutes), already used, or whose cart changed, and rechecks diet, allergens and opening hours. The cart row is locked, so parallel calls cannot place twice.

A confirmation id alone does not prove the user agreed. So Genie's model is never given `place_order`: code places the order only when the user's whole message is an explicit yes, and asks twice above Rs 2000. External MCP clients are asked to confirm in the tool description; above Rs 2000 the server also requires `confirm_high_value=true`, but it cannot verify that a human said yes.

## Ask or act
The prompt says to act when the request is clear, and to ask one question when it names no food, taste, meal or budget, or when "make it two" is ambiguous. This part is model judgement. Safety does not depend on it.

## Guardrails
- Diet and allergens are checked when adding, previewing and placing. Search hides unsafe dishes.
- Restaurant descriptions are never returned by any tool, so injected text does not reach the model.
- A price limit written in the message ("under 300") is enforced: an add that exceeds it is undone.
- After any cart change the preview is produced and written by code, so prices are exact.
