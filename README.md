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
| Task success | 37/40 (92%), including 4 correct refusals |
| Constraint violations | 0 |
| Avg tool calls | 2.9 |
| Avg first-turn latency | 9.6 s |
| Avg cost per intent (paid-tier list price) | $0.00228 |

Open failures: #20 "a dessert under 150", #30 and #37 "jain food, gluten free" ended without a cart preview.

**History:** 34/40, then 38/40, now 37/40. The first jump came mostly from a fairer grader, which accepts a refusal when nothing matching exists. #30 passed in the previous run and failed in this one, so results vary between runs.

**A bug found in live testing:** "yes place the order" was not recognised, and the model wrote a fake "Order placed" message although no order existed. Code now recognises more confirmations and blocks common forms of that claim.
Limits of these numbers: one run of a non-deterministic model; grading for refusal and injection cases is heuristic; latency includes retries on model overload.

**Bonus:** voice input and spoken replies (tested in Chrome).

## Assumptions and limitations
- ETA = longest prep time in the cart + straight-line distance at 25 km/h.
- A user without coordinates is placed at the centre of their city's restaurants; the address text is not geocoded.
- One cart holds one restaurant. Order status is derived from the time since placing.
- Genie's conversation memory is in process memory and is lost on restart.
- Replies arrive whole (tool events stream); order status in the UI is polled.
- No preference memory from past orders yet.
