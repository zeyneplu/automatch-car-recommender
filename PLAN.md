# AutoMatch improvement plan

Working branch: `build`. One step per turn; each step ends with something run and verified.

## What the project is today

A preference-based Honda recommender with three front ends over one scoring function:

| Piece | What it does |
|---|---|
| `backend/automatch_engine.py` | The recommendation logic: `calculate_score(row, prefs)` (hand-written weighted rules: budget, seats, and five priority tags `safety / winter / tech / music / speed`), plus a terminal (CLI) quiz. |
| `backend/main.py` | FastAPI app: `GET /inventory`, `POST /match` (top 3 by score). |
| `app.py` | Streamlit UI (landing → quiz → top-3 gallery) calling the engine directly. |
| `frontend/` | React + Vite + Tailwind UI calling the FastAPI backend on `localhost:8000`. |
| `backend/honda_data.xlsx`, `Inventory/honda_data.xlsx` | 32 Honda trims × 17 columns. Same cell contents in both files. |
| `scrape_honda.py` | Dealer-site scraper (not run; see below). |

## Findings from the first read and run (Python 3.13, Node 22)

What works:
- `cd backend && uvicorn main:app` — both endpoints return sensible results.
- `cd frontend && npm ci && npm run build && npm run lint` — builds and lints clean.
- `calculate_score` itself is deterministic and testable.

Bugs and gaps (file:line refer to the code before any fixes):
1. **No dependency list.** No `requirements.txt`; a clean checkout cannot be installed without guessing. *(fixed in step 1)*
2. *(fixed in step 2)* **Engine cannot find its data unless run from `backend/`.** `automatch_engine.py:13` reads `'honda_data.xlsx'` relative to the current directory. `streamlit run app.py` from the repo root therefore gets `None`: the landing page silently drops the inventory spotlight and the quiz page crashes at `app.py:220` (`None[...]`).
3. *(fixed in step 6)* **Streamlit app crashes with no internet.** `app.py:18-26` downloads two Lottie animations at import time with no timeout or error handling; any network failure is an unhandled exception before the page renders. (Observed here: `ProxyError` → blank app.)
4. *(fixed in step 5)* **`backend/main.py` only imports from inside `backend/`** (`import automatch_engine`), and repeats the load/score/sort logic instead of sharing it with the engine. `/match` results lack the `Year` / `Model_Name` fields the engine adds.
5. *(fixed in step 3; the API uses the cleaned data from step 5)* **Dirty data.** Row 26 (Odyssey Sport-L) has `AWD = "No "` with a trailing space, so it dodges the −20 "no AWD" winter penalty and outranks otherwise identical cars. Several `Model` values also have trailing spaces. No whitespace normalisation on load.
6. *(fixed in steps 4–5)* **Priorities are case-sensitive in the API** (`"Safety"` is silently ignored); unknown tags are silently ignored too.
7. *(f-string fixed in step 2; CLI typos still open)* **Missing f-string** at `automatch_engine.py:28` prints the literal text `{len(df)}`. Typos in CLI output ("Prince", "seaets").
8. *(fixed in step 7)* **Score shown as a percentage.** `app.py:267` renders the raw score as "NN% MATCH", but the score is an unbounded point total (can exceed 100 or go negative).
9. *(placeholder fallback in step 8; real photos still needed from the owner)* **Car images do not exist.** `main.py` returns paths like `/cars/accord.png`; `frontend/public/` contains only `vite.svg`, so every card shows a broken image (the Unsplash fallback never triggers because `img` is always set).
10. *(fixed in step 8)* **Frontend hard-codes `http://localhost:8000`** and `frontend/README.md` is the untouched Vite template.
11. *(fixed: Streamlit in step 7, React in step 8)* **UI copy overstates the project**: "AI-driven configurator", "30+ vehicle attributes", "specific VIN", "live inventory" (`app.py:121`, `app.py:246`). The data has 17 columns, no VINs, and is a static spreadsheet.
12. **scikit-learn is not used anywhere** — no import, no dependency. The "ML" in the resume line is currently hand-tuned rule weights. See "Needs from owner".
13. *(fixed in step 3)* `REQUIRED_COLUMNS` (`automatch_engine.py:6`) is defined but never checked.
15. *(fixed in step 7)* In the Streamlit gallery the "why" lines ("Safety Suite: Blind Spot Info") render below each card, not inside it, because Streamlit puts each `st.markdown` call in its own block, so the card's opening `<div>` and closing `</div>` never wrap them. The "← Modify Search" button text is dark on the red button and nearly unreadable.
16. *(found and fixed in step 8)* **React quiz reset itself.** Choosing a seat option or moving the budget slider sent the quiz back to step 1, because `QuizPage` is declared inside `App` and kept `step` in its own state, so every preference change remounted it. After a search, "Refine Parameters" showed the loading spinner forever (and so did a failed API call), because `loading` was only cleared when a stale `inventory.length` was 0.
17. *(found in step 8, not fixed)* If the backend answers with an HTTP error (e.g. 500), the React app stores the error body as the result list and the results page breaks; it needs a `res.ok` check with its own test.
14. *(fixed in step 9)* README is a short stub with no setup or run instructions.

## Steps

- [x] **1. Dependencies + test scaffold.** `requirements.txt`, `requirements-dev.txt`, `pytest.ini`, and characterization tests that pin current `calculate_score` behaviour (unit cases + the real inventory). No behaviour changes.
- [x] **1a. Test gate (added at the coordinator's request).** `.claude/settings.json` registers a Claude Code Stop hook that runs `.claude/hooks/run-tests.sh`: pytest must pass before an agent turn can end (exit 2 + failing output on failure; exits 0 immediately when `stop_hook_active` is true so it cannot loop).
- [x] **1b. Project skills (added at the coordinator's request).** `.claude/skills/` holds `test-driven-development`, `verification-before-completion` and `systematic-debugging`, copied unedited from obra/superpowers at commit `22f0b46` (MIT, licence in `.claude/skills/SUPERPOWERS-LICENSE`). Every later step follows the first two; the third is used when a test or build fails unexpectedly. Where a skill conflicts with the working rules (one step per turn, `build` only, no PR, no questions to the owner), the working rules win.
- [x] **2. Make data loading location-independent.** Engine loads `honda_data.xlsx` relative to its own file; fix the f-string. Test: `load_and_clean_data()` works from the repo root and adds `Year` / `Model_Name`.
- [x] **3. Clean data on load.** Strip whitespace in text columns, validate `REQUIRED_COLUMNS`. Test: the `"No "` Odyssey row now takes the winter penalty; missing column gives a clear error.
- [x] **4. One shared `recommend(df, prefs, top_n)` function** in the engine (score → filter → sort), normalising priority case. CLI uses it. Tests for ordering, empty result, case-insensitivity.
- [x] **5. Backend on the shared function.** `backend/main.py` importable from the repo root and from `backend/`; uses `load_and_clean_data` + `recommend`. API tests with FastAPI `TestClient` for `/inventory` and `/match` (including validation errors).
- [x] **6. Streamlit app robust offline.** Lottie fetch with timeout and graceful fallback; handle missing data instead of crashing; use `recommend`. Verify with Streamlit `AppTest` walking landing → quiz → gallery with no network.
- [x] **7. Honest score display and explanations.** Stop labelling raw points as "%"; show which selected priorities each car satisfied (shared helper used by Streamlit and returned by the API). Tests for the helper.
- [x] **8. Frontend tidy.** API base URL from `VITE_API_URL` (default `localhost:8000`); image fallback when the car image fails to load; replace template `frontend/README.md`; remove the React UI's unsupported claims ("MATCH ACCURACY 99.8%", "QUANTUM MATCHING") and show the API's `Reasons`. Verify: lint, build, and a Playwright run of the quiz against the real backend.
- [x] **9. README rewrite.** Accurate description, setup from a clean checkout, how to run each of the three interfaces and the tests, how scoring works, known limitations. Verify by following it in a fresh virtualenv.
- [x] **10. CI.** GitHub Actions workflow on `build`/PRs: pytest + frontend lint/build.
- [ ] **11. PROPOSAL (needs owner approval before any code is merged): a small, genuine scikit-learn component.** Write `docs/sklearn-proposal.md` and a standalone, opt-in `experiments/` script — nothing wired into the app. Proposed design: encode each car as a feature vector (`StandardScaler` on Price/MPG/HP/Seats/Screen + one-hot/binary features), turn user preferences into an "ideal car" query vector, rank with `sklearn.neighbors.NearestNeighbors`, and report agreement with the current weighted scorer (top-3 overlap / rank correlation over a grid of preference profiles). Stated honestly: with 32 rows and no user feedback data there is nothing to *train* a learned ranker on, so this is similarity search, not a trained model.

## Decisions

- **Tests before fixes.** Step 1 pins current behaviour; each later bug fix updates the relevant test in the same commit so the change is visible.
- **`backend/honda_data.xlsx` is the canonical dataset** because it is the file the code reads. `Inventory/honda_data.xlsx` is left in place untouched.
- **`requirements.txt` uses lower bounds**, not exact pins; verified with pandas 3.1, FastAPI 0.165, Streamlit 1.68, pytest 9.2 on Python 3.13. Test-only packages live in `requirements-dev.txt`.
- **`pytest.ini` sets `pythonpath = .`** so tests import `backend.automatch_engine` from the repo root without packaging changes.
- **Scraper not run** (instruction: do not hit the live site). It is left as is.
- **No scikit-learn code is added without the owner's approval**; step 11 produces a proposal and an isolated experiment only.
- **Engine data path:** `DATA_FILE` is resolved from `automatch_engine.py`'s own location (`backend/honda_data.xlsx`), not the working directory. `backend/main.py` keeps its own path logic until step 5.
- **Bad data file:** `load_and_clean_data(path=DATA_FILE)` keeps its existing contract (prints a message and returns `None`) instead of raising, because `app.py` and the CLI already handle `None`. A missing required column is reported by name. All text cells are whitespace-stripped after `fillna("No")`.
- **Effect of the whitespace fix on results:** for 7-seat + `winter`, Odyssey Sport-L drops from #2 (score 37.6) to out of the top 3 (17.6) at a $50k budget, and from #1 (27.6) to #4 (7.6) at $45k; the 5-seat `safety, tech` top 3 is unchanged.
- **`recommend(df, prefs, top_n=3)`** returns a new DataFrame (input untouched) with a `Match_Score` column, disqualified cars (score ≤ −100) removed, best first. Priority tags are lower-cased and stripped there; `calculate_score` itself is unchanged. Unknown tags are still ignored silently.
- **Ties keep inventory (spreadsheet) order** (stable sort). The old code used pandas' default quicksort, whose tie order is arbitrary. Over a grid of 544 profiles (budgets $20k–$60k in $2.5k steps × 5/7 seats × 0–2 priorities), 42 top-3 lists changed, and in all 42 the scores are identical rank by rank: only tied cars swapped places. Since step 6, the CLI, the API and Streamlit all rank through `recommend()`.
- **API:** `backend/main.py` imports the engine as `backend.automatch_engine` and falls back to `automatch_engine`, so both `uvicorn backend.main:app` (repo root) and `cd backend && uvicorn main:app` work. Both endpoints go through `load_and_clean_data` (cleaned data, plus `Year` and `Model_Name` fields) and `/match` uses `recommend`. If the data cannot be loaded, the endpoints return HTTP 500 "Inventory data could not be loaded" instead of a stack trace. Response shapes are otherwise unchanged, so the React app needs no change.
- **`httpx2` added to `requirements-dev.txt` next to `httpx`:** the current Starlette TestClient warns when it uses `httpx`; older Starlette versions (still allowed by `fastapi>=0.115`) need `httpx`. Both are test-only.
- **Streamlit offline behaviour:** the two Lottie animations are decoration, so `load_lottie_url` uses a 5 s timeout and returns `None` on any network or JSON error. The page then renders without them. If the inventory cannot be loaded, each page shows one `st.error` and stops instead of crashing. `load_and_clean_data(path=None)` now looks up `DATA_FILE` at call time, so tests (and the app) can point it at another file.
- **Streamlit tests use `streamlit.testing.v1.AppTest`** with `requests.get` replaced by a function that raises `ConnectionError`, and `socket.connect` disabled, so they never touch the network and stay deterministic in CI.
- **Scores and reasons:** `recommend()` sorts on full-precision scores, then rounds `Match_Score` to one decimal and adds a `Reasons` list from the new `explain(row, prefs)`. Reasons are the budget position ("$2,250 under budget", "Right at your budget", "$1,500 over budget (within the 10% allowance)") plus each feature that earned points under a selected priority. Penalties are not listed as reasons. The API returns both fields; Streamlit shows "NN pts" and the reasons inside each card. The old "Performance: V6 Engine" line was dropped: the data has horsepower, not engine type. Rounding uses Python's float rounding, so 53.85 shows as 53.8.
- **Copy toned down by default** (owner item 5): the Streamlit landing and gallery no longer say "AI-driven", "30+ vehicle attributes", "specific VIN" or "live inventory".
- **Button contrast:** the global `p { color: #444 }` rule was overriding the white button label (measured in a browser: #444 on #CC0000, 1.65:1). A `.stButton > button p` rule restores white (5.89:1, WCAG AA for this bold label).
- **React API address:** `frontend/src/api.js` reads `VITE_API_URL` (default `http://localhost:8000`, trailing slash dropped). Missing car photos fall back once to `public/cars/placeholder.svg` (a neutral outline drawn for this repo).
- **React tests without new dependencies:** unit tests use Node's built-in runner (`npm test`). The browser test (`npm run test:e2e`, `node:test` + Playwright) needs both servers running and Playwright available; it skips itself otherwise. Playwright is deliberately not added to `package.json`: its browser download is large and version-coupled. The e2e test is not part of the Stop-hook gate.
- **React quiz fix:** `step` moved from `QuizPage` into `App` and the quiz is rendered as `QuizPage()` rather than `<QuizPage />`, so changing preferences no longer remounts it. Side effect: "Refine Parameters" returns to the step you left (step 3) with your settings kept. Moving all pages out of `App` would be the cleaner fix but is a larger refactor than this step.
- **React wording removed (no code backs it).** Exact originals in `frontend/src/App.jsx` before step 8 (commit `61010d5`), for the owner to restore or reword:
  - line 32 (navbar): `LUTE RILEY <span className="text-white/40 font-light">AI</span>` → now `LUTE RILEY`
  - line 90 (landing intro): `Bypass the showroom. Our proprietary AI analyzes millions of data points to seamlessly construct the optimal automotive match for your lifestyle.` → now `Bypass the showroom. Tell us your budget, seating and priorities, and the matcher scores every Honda trim in the inventory to find your best fit.`
  - line 98 (landing button): `INITIALIZE AI` → now `START MATCHING`
  - lines 119–124 (hero overlay, removed): `MATCH ACCURACY` / `99.8%` (with a green check icon)
  - lines 125–131 (hero overlay, removed): `ANALYZING` / `LIVE DATA` (with a pulsing Activity icon)
  - line 180 (loading screen title): `QUANTUM MATCHING` → now `FINDING MATCHES`
  - line 181 (loading screen subtitle): `Cross-referencing global inventory...` → now `Scoring every trim against your preferences...`
- **React wording left as is (style, not a factual claim):** "SYSTEM MATCHES.", "Full Telemetry", "Acquire Target", "Return to Matrix", "Classified Specs", "Constriction Threshold Reached". Two possible slips for the owner to check: the #1 badge says "OPTIONAL MATCH" (probably meant "OPTIMAL MATCH"), and "UNITS FOUND" shows 3 because the API returns the top 3, not every match.
- **README (step 9)** describes only what runs today and says nothing about ML or scikit-learn (see Needs from owner 1). Every command in it was run as written in a fresh clone (Python 3.13 venv, Node 22): setup, CLI, Streamlit on :8501, uvicorn on :8000 (`/inventory`, `/match`, 422, `/docs`), pytest 78 passed, and frontend `npm ci`/lint/`npm test`/build/dev plus e2e 6/6 on the default ports. The scraper is described from its code; it was not run.
- **CI (step 10):** `.github/workflows/ci.yml` runs on pushes to `build`, on every pull request and by hand (`workflow_dispatch`). Two jobs: Python 3.13 `pip install -r requirements-dev.txt` + `python -m pytest`; Node 22 `npm ci`, `npm run lint`, `npm test`, `npm run build` in `frontend/`. `permissions: contents: read`, `persist-credentials: false`, no secrets, 10-minute timeouts, superseded runs cancelled. The Playwright browser test is not run in CI (Playwright is not a dependency). Actions are referenced by major tag (`actions/checkout@v6`, `actions/setup-python@v6`, `actions/setup-node@v6`, all on the Node 24 runtime; the first run on v4/v5 warned that Node 20 is deprecated), not pinned to commit SHAs.
- **Test gate skips rather than blocks when pytest is not installed** (prints a warning, exits 0), so a fresh container without dependencies is not trapped. It prefers `.venv/bin/python`, runs `pytest -q -x` under a 100 s limit (hook timeout 120 s). It gates the Python tests only; the frontend build is left to CI (step 10).
- Virtualenvs, `node_modules/`, `dist/` and pytest caches are never committed (`.gitignore` extended with `.venv/` and `.pytest_cache/`).

## Needs from owner

1. **scikit-learn gap.** The resume says "ML Car Recommendation System (Python, scikit-learn)" but the repo contains no scikit-learn and no trained model — recommendations come from hand-written weights. Either approve the step-11 component (and describe it accurately as nearest-neighbour similarity ranking), or reword the resume line to something like "preference-based weighted-scoring recommender (Python, pandas, FastAPI, React)" until it is true.
2. **Car images.** The backend refers to `/cars/civic-type-r.png`, `/cars/accord.png`, `/cars/crv.png`, `/cars/prologue.png`, `/cars/placeholder.png`; none are in the repo. Please add images you have the right to use to `frontend/public/cars/`, or confirm a neutral placeholder is fine.
3. **Where the dataset came from.** `scrape_honda.py` writes `Lute_Riley_API_Data.xlsx` with columns (VIN, Engine, MSRP, …) that do not match `honda_data.xlsx` (Screen, Sound, BlindSpot, …), so the inventory file appears to be hand-assembled rather than scraper output. Please confirm, so the README can say so accurately.
4. **Dealer branding and the scraper.** The UIs present themselves as "Lute Riley Honda" (a real dealership), and the scraper calls an undocumented dealer endpoint with a browser User-Agent. For a public portfolio repo, consider neutral branding and checking the site's terms/robots.txt. Also, the commented-out block at the top of `scrape_honda.py` contains a university email address — remove it if you do not want it public.
5. **Marketing copy** ("AI-driven", "30+ attributes", "specific VIN", "live inventory") is not accurate. Default if no answer: step 7 tones it down to match what the code does.
6. **License.** There is none; say which you want (MIT is the usual portfolio default).

## Looks unused / duplicated (left in place, not deleted)

- `Inventory/honda_data.xlsx` — same contents as `backend/honda_data.xlsx`; nothing reads it.
- `scrape_honda.py:1-125` — an older HTML scraper, entirely commented out.
- `Sunroof`, `Type`, `MPG` columns — not used by scoring (`MPG` is displayed only).
- `frontend/src/App.css`, `frontend/src/assets/react.svg` — Vite template leftovers, confirmed in step 8 to be imported nowhere; `frontend/public/vite.svg` is still the page favicon (`index.html`).
- `import json`, `import pandas` in `app.py` (the unused `pandas`/`os` imports in `backend/main.py` were removed in step 5); `import time` + `time.sleep(1)` in the CLI.
