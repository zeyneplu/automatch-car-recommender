from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
try:  # run from the repo root (tests, `uvicorn backend.main:app`)
    from backend import automatch_engine as engine
except ImportError:  # run from inside backend/ (`uvicorn main:app`)
    import automatch_engine as engine

app = FastAPI()

# 1. ALLOW REACT TO TALK TO THIS SCRIPT
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. DEFINE THE DATA SHAPE (Must match what React sends)
class UserPreferences(BaseModel):
    budget: int
    min_seats: int
    priorities: list[str]

# 3. HELPER: FIX IMAGE PATHS
# Since your Excel doesn't have image links, we auto-assign them based on model name
def assign_assets(row):
    model = str(row.get('Model', '')).lower()
    if 'civic' in model: return '/cars/civic-type-r.png'
    if 'accord' in model: return '/cars/accord.png'
    if 'cr-v' in model: return '/cars/crv.png'
    if 'prologue' in model: return '/cars/prologue.png'
    return '/cars/placeholder.png'

# --- API ENDPOINTS ---

def load_inventory():
    """Loads and cleans the Excel data through the engine, or fails with a 500."""
    df = engine.load_and_clean_data(engine.DATA_FILE)
    if df is None:
        raise HTTPException(status_code=500, detail="Inventory data could not be loaded (see server log)")
    return df

@app.get("/inventory")
def get_inventory():
    """Sends the cleaned Excel data to React"""
    df = load_inventory()

    # Add the 'img' column so React can show pictures
    df['img'] = df.apply(assign_assets, axis=1)

    return df.to_dict(orient="records")

@app.post("/match")
def match_car(prefs: UserPreferences):
    """The Brain: Receives React input -> Runs YOUR Engine -> Returns Winners"""
    df = load_inventory()

    # React sends: { budget: 40000, min_seats: 5, priorities: ['safety'] }
    # recommend() scores, filters, sorts and keeps the top 3
    results = engine.recommend(df, prefs.model_dump(), top_n=3)

    # Add Images for the UI
    results['img'] = [assign_assets(car) for _, car in results.iterrows()]

    return results.to_dict(orient="records")
