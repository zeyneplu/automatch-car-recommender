# AutoMatch React frontend

A React + Vite + Tailwind single-page UI for the recommender. It talks to the FastAPI backend in `../backend`:

- `GET /inventory` on load
- `POST /match` with `{ budget, min_seats, priorities }` when you run the quiz; it shows the top 3 cars with their score (points) and the reasons from the backend.

## Run it

Start the backend first (from the repository root, with the Python requirements installed):

```bash
uvicorn backend.main:app --port 8000
```

Then the frontend:

```bash
cd frontend
npm ci
npm run dev          # http://localhost:5173
```

The backend only accepts browser requests from `http://localhost:5173` (CORS), so keep the dev server on that port.

### Pointing at a different backend

The API address defaults to `http://localhost:8000`. Set `VITE_API_URL` to change it; it is read when the dev server starts or when you build:

```bash
VITE_API_URL=http://localhost:9000 npm run dev
VITE_API_URL=https://api.example.com npm run build
```

## Checks

```bash
npm run lint         # ESLint
npm test             # unit tests (Node's built-in test runner, no extra packages)
npm run build        # production build into dist/
```

`npm run test:e2e` drives the app in a real browser with Playwright. It needs both servers running (as above) and Playwright installed (`npm i -D playwright && npx playwright install chromium`; it is not a project dependency). Without Playwright the e2e tests are skipped. Set `E2E_URL` if the frontend is not on `http://localhost:5173`.

## Car images

The repository contains no car photos yet. The backend suggests paths such as `/cars/accord.png`; when an image is missing, the card shows `public/cars/placeholder.svg` instead. Put real images in `public/cars/` with those names to use them.
