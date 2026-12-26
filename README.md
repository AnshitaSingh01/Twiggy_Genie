# Twiggy Genie

Order food from any MCP-capable assistant, or from Genie, the web chat.

| | URL |
|---|---|
| Web app | https://twiggy-genie-psi-teal.vercel.app |
| API docs | https://twiggy-genie-r4e6.onrender.com/docs |
| MCP endpoint (Streamable HTTP) | https://twiggy-genie-r4e6.onrender.com/mcp |

## Get a test token
    curl -X POST BACKEND_URL/api/eval/token -H "Content-Type: application/json" \
      -d '{"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}'
This creates a fresh user. The token is a bearer token, valid for 7 days. The endpoint is open because the test contract requires it.

## Connect an MCP client
    npx @modelcontextprotocol/inspector --cli BACKEND_URL/mcp --transport http \
      --header "Authorization: Bearer TOKEN" --method tools/list

Tools: search_restaurants, get_menu, add_to_cart, view_cart, preview_order, place_order, track_order, cancel_order.

## Run locally
Backend (put restaurants.json, dishes.json and intents.json in backend/data/):

    cd backend
    pip install -r requirements.txt
    cp .env.example .env      # DATABASE_URL, JWT_SECRET, GEMINI_API_KEY, GEMINI_MODEL
    python seed.py
    uvicorn app.main:app --reload

Frontend:

    cd frontend
    npm install
    npm run dev

Tests: `pip install pytest` then, in backend/, `python -m pytest`.

## Evals
`python -m evals.run_evals` (in backend/) runs the sample intents through the HTTP API.

Model: gemini-3.5-flash-lite. 40 intents. Clock fixed at 13:00 IST.

| Metric | Value |
|---|---|
| Task success | 39/40 (98%), including 4 correct refusals |
| Constraint violations | 0 |
| Avg tool calls | 3.4 |
| Avg first-turn latency | 13.5 s |
| Avg cost per intent (paid-tier list price) | $0.00298 |

Open failure: #20 "a dessert under 150". The agent said none was available. A manual search of Desserts restaurants found no match, but the grader checks all dishes under 150, so it did not count the refusal.

History: 34/40, 38/40, 37/40, 39/40. The first jump came mostly from a fairer grader. Later runs include prompt and language fixes; results also vary between runs.

Limits: the model is non-deterministic, grading for refusal and injection cases is heuristic, and latency includes retries.

## Assumptions and limitations
- ETA = longest prep time in the cart + straight-line distance at 25 km/h.
- A user without coordinates is placed at the centre of their city's restaurants; the address text is not geocoded.
- One cart holds one restaurant. Order status is derived from the time since placing.
- Genie's conversation memory is in process memory and is lost on restart.
- Replies arrive whole (tool events stream); order status in the UI is polled.
- No preference memory from past orders yet.
