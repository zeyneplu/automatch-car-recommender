# AutoMatch Car Recommender

A preference-based recommender for Honda vehicles. You give a budget, how many seats you need and which features matter to you; it scores every trim in a small inventory spreadsheet with a hand-weighted rule set and returns the three best matches, each with the reasons it scored well.

The same scoring engine is used by three interfaces:

| Interface | What it is | Start it with |
|---|---|---|
| Command line | Terminal quiz that prints the top 3 | `python backend/automatch_engine.py` |
| Streamlit app | Web UI in one Python process | `streamlit run app.py` |
| FastAPI + React | REST API (`backend/main.py`) and a React/Vite/Tailwind single-page app (`frontend/`) | see [FastAPI backend + React frontend](#fastapi-backend--react-frontend) |

Built with Python (pandas, FastAPI, Streamlit) and JavaScript (React, Vite, Tailwind CSS).

## The data

`backend/honda_data.xlsx` holds 32 trims of nine models (Accord, Civic, CR-V, HR-V, Odyssey, Passport, Pilot, Prologue, Ridgeline), model years 2025–2026, priced $24,250–$54,580. It has 17 columns: `Model`, `Trim`, `Price`, `Type`, `MPG`, `HP`, `Seats`, `Screen`, `AppleCP`, `Sound`, `Material`, `BlindSpot`, `HeatedSeats`, `Sunroof`, `AWD`, `ParkingSensors`, `RemoteStart`.

It is a static file. Nothing in the app fetches live inventory or prices.

When the file is loaded, empty cells become `"No"`, stray spaces are trimmed from text cells, and `Year` and `Model_Name` columns are derived from `Model`. If a required column is missing, loading stops with a message naming it.

## How scoring works

All of this is in `backend/automatch_engine.py`: `calculate_score`, `recommend` and `explain`.

**Hard limits:** a car is left out if it has fewer seats than you need, or if it costs more than 10% over your budget.

**Budget:**
- Under budget: +2 points per $1,000 saved, capped at +20.
- Over budget by up to 10%: −5 points per $500 over.

**Priorities:** each one you pick adds or removes points.

| Priority | Points |
|---|---|
| `safety` | blind-spot monitoring +30 (none: −40), parking sensors +15 |
| `winter` | all-wheel drive +25 (none: −20), heated seats +15, remote start +10 |
| `tech` | screen 9" or larger +15, wireless Apple CarPlay +15 |
| `music` | Bose audio +25, leather seats +10 |
| `speed` | more than 250 hp +20, under 190 hp −20 |

How the result is built:
- Priority tags are matched case-insensitively. Unknown tags are ignored.
- The top 3 are returned, highest score first. Cars with exactly equal scores stay in spreadsheet order.
- Scores are points, not percentages. The API and the web apps show them to one decimal; the command line shows whole points.
- Each result carries `Reasons`: how far under or over budget it is, plus each feature that earned points under a priority you chose.

Example: with a $40,000 budget, 5 seats and `safety`, the top result is the 2026 HR-V EX-L at 65 points. It is $10,350 under budget (+20), has blind-spot monitoring (+30) and parking sensors (+15).

## Setup

Tested with Python 3.13 and Node.js 22. From a fresh clone:

```bash
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt      # or requirements-dev.txt to also run the tests
```

## Running it

Run these from the repository root with the virtual environment active.

### Command line

```bash
python backend/automatch_engine.py
```

It asks for a budget, whether you need a third row, and your priorities (comma-separated, e.g. `safety, tech`), then prints the top 3.

### Streamlit app

```bash
streamlit run app.py                 # opens http://localhost:8501
```

The landing page downloads two decorative animations from lottie.host. Without internet access the app still works; it just shows no animations.

### FastAPI backend + React frontend

```bash
uvicorn backend.main:app --port 8000
```

You can also run it from inside `backend/` with `uvicorn main:app`. It has two endpoints:

- `GET /inventory`: all 32 cleaned rows, each with an image path.
- `POST /match`: send `{"budget": 40000, "min_seats": 5, "priorities": ["safety"]}`; get back the top 3, each with `Match_Score` and `Reasons`. A malformed body gets HTTP 422.

Interactive API docs are at http://localhost:8000/docs.

Then, in a second terminal:

```bash
cd frontend
npm ci
npm run dev                          # http://localhost:5173
```

The backend only allows browser requests from `http://localhost:5173`. To point the frontend at a backend on another address, set `VITE_API_URL` (see `frontend/README.md`).

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest                     # scoring, cleaning, recommend/explain, API and Streamlit tests
```

The Python suite covers:
- the scoring rules;
- data loading and cleaning;
- `recommend` and `explain`;
- both API endpoints (with FastAPI's TestClient);
- the Streamlit pages, run headless with the network disabled.

Frontend:

```bash
cd frontend
npm run lint
npm test                             # unit tests, Node's built-in test runner
npm run build
npm run test:e2e                     # browser test; needs both servers running and Playwright installed
```

A test gate for Claude Code sessions is included: `.claude/settings.json` registers a Stop hook that runs `.claude/hooks/run-tests.sh`, so an agent turn cannot end while the Python tests are failing. You can run the script by hand too; it exits 0 when the suite passes and 2 (with the failing output) when it does not.

## Project structure

```
backend/automatch_engine.py   scoring engine + command-line quiz
backend/main.py               FastAPI app
backend/honda_data.xlsx       the inventory data the app uses
app.py                        Streamlit app
frontend/                     React + Vite + Tailwind app (see frontend/README.md)
tests/                        pytest suite
Inventory/honda_data.xlsx     a copy of the inventory file (not read by the code)
scrape_honda.py               dealer-inventory scraper (not used by the app, see below)
PLAN.md                       improvement plan, decisions and open questions
```

## Limitations

- **Rules, not learning.** The weights are hand-set. Nothing is trained on user behaviour, and there is no feedback data to train on.
- **Small, static data.** 32 trims in one spreadsheet. Prices and features are whatever the file says.
- **No car photos.** The React app shows a placeholder image for every car. The Streamlit app shows none.
- **Top 3 only.** Every interface shows only the top three, and the React "units found" count is always that top 3.
- **Simple reasons.** They list what earned points, not penalties (for example, "no all-wheel drive").
- **The React quiz offers four of the five priorities** (no `music`), and its budget slider goes to $80,000. The Streamlit slider stops at $60,000.
- **HTTP errors in the React app.** If the backend answers `/match` with an error status (e.g. 500), the results page does not handle it yet.
- **The scraper is unused.** `scrape_honda.py` calls a dealer website's inventory endpoint and writes a different set of columns (VIN, MSRP, engine) from those in `honda_data.xlsx`, so it does not produce the file the app uses. It was not run or tested as part of this project.

## Credits

The agent working-method skills in `.claude/skills/` (`test-driven-development`, `verification-before-completion`, `systematic-debugging`) are copied unmodified from [obra/superpowers](https://github.com/obra/superpowers) by Jesse Vincent, MIT licensed; see `.claude/skills/SUPERPOWERS-LICENSE`. They guide Claude Code sessions and are not part of the application.
