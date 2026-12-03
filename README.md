# AutoMatch Car Recommender

Preference-based Honda vehicle recommendation system built with React, FastAPI, and Streamlit
Car recommendation system for Honda inventory using weighted matching and full-stack app components
## Project Structure
- `app.py` – main application entry point
- `backend/` – recommendation logic and backend components
- `frontend/` – user interface
- `Inventory/` – vehicle dataset files
- `scrape_honda.py` – data scraping script

## Tests
```
pip install -r requirements-dev.txt
python -m pytest
```
The tests cover the scoring function in `backend/automatch_engine.py`.

A test gate for Claude Code sessions is included: `.claude/settings.json` registers a Stop hook that runs `.claude/hooks/run-tests.sh`, so an agent turn cannot end while the tests are failing. You can run the script by hand too; it exits 0 when the suite passes and 2 (with the failing output) when it does not.

## Credits
The agent working-method skills in `.claude/skills/` (`test-driven-development`, `verification-before-completion`, `systematic-debugging`) are copied unmodified from [obra/superpowers](https://github.com/obra/superpowers) by Jesse Vincent, MIT licensed; see `.claude/skills/SUPERPOWERS-LICENSE`. They guide Claude Code sessions and are not part of the application.
