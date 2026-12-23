# Twiggy Genie

## Run the backend
    cd backend
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env          # fill in DATABASE_URL and JWT_SECRET
    # copy restaurants.json and dishes.json into backend/data/
    python seed.py
    uvicorn app.main:app --reload

## Get a test token
    curl -X POST http://localhost:8000/api/eval/token -H "Content-Type: application/json" \
      -d '{"diet":"veg","allergens":["peanut"],"city":"Pune","budget":500}'
