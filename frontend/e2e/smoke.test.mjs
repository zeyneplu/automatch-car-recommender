// End-to-end smoke test: drives the React app in a real browser against the real backend.
// Needs both servers running (see frontend/README.md):
//   backend:  uvicorn backend.main:app --port 8000          (or another port)
//   frontend: VITE_API_URL=http://localhost:<port> npm run dev
// Then: E2E_URL=http://localhost:5173 npm run test:e2e
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
let chromium;
try {
  ({ chromium } = require('playwright'));
} catch {
  chromium = null;
}
const URL = process.env.E2E_URL || 'http://localhost:5173';
const skip = chromium ? false : 'playwright is not installed (npm i -D playwright && npx playwright install chromium)';

let browser, page;
const failedRequests = [];

before(async () => {
  if (skip) return;
  browser = await chromium.launch();
  page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  page.on('requestfailed', (r) => failedRequests.push(r.url()));
  page.on('response', (r) => { if (r.status() >= 400) failedRequests.push(`${r.status()} ${r.url()}`); });
});
after(async () => { if (browser) await browser.close(); });

async function runQuiz() {
  await page.goto(URL, { waitUntil: 'networkidle' });
  await page.getByRole('button', { name: /matchmaker/i }).click();
  await page.getByRole('button', { name: /safety/i }).click();
  await page.getByRole('button', { name: /next phase/i }).click();
  await page.getByRole('button', { name: /next phase/i }).click();
  await page.locator('input[type=range]').fill('40000');
  await page.getByRole('button', { name: /execute search/i }).click();
}

test('choosing seats and budget keeps the quiz on the current step', { skip }, async () => {
  const step = () => page.locator('text=/^\\d \\/ 3$/').innerText();
  await page.goto(URL, { waitUntil: 'networkidle' });
  await page.getByRole('button', { name: /matchmaker/i }).click();
  await page.getByRole('button', { name: /next phase/i }).click();
  await page.getByRole('button', { name: /extended capacity/i }).click();
  assert.equal(await step(), '2 / 3');
  await page.getByRole('button', { name: /next phase/i }).click();
  await page.locator('input[type=range]').fill('45000');
  assert.equal(await step(), '3 / 3');
});

test('landing page makes no unsupported claims', { skip }, async () => {
  await page.goto(URL, { waitUntil: 'networkidle' });
  const text = await page.locator('body').innerText();
  for (const claim of ['99.8%', 'MATCH ACCURACY', 'LIVE DATA', 'INITIALIZE AI', 'millions of data points']) {
    assert.ok(!text.includes(claim), `landing still shows "${claim}"`);
  }
  assert.doesNotMatch(text, /\bAI\b/, 'landing still claims AI');
});

test('search shows three matches with the reasons from the API', { skip }, async () => {
  await runQuiz();
  const loadingText = await page.locator('body').innerText();
  assert.ok(!/QUANTUM MATCHING|global inventory/i.test(loadingText), 'loading screen still claims quantum/global search');
  await page.getByText(/under budget/).first().waitFor({ timeout: 10000 });
  const cards = page.locator('[data-testid="match-card"]');
  assert.equal(await cards.count(), 3);
  const first = await cards.first().innerText();
  assert.match(first, /HR-V/);
  assert.match(first, /\$10,350 under budget/);
  assert.match(first, /Blind-spot monitoring/);
  assert.match(first, /65 pts/);
});

test('every car image on the results page loads', { skip }, async () => {
  const imgs = page.locator('[data-testid="match-card"] img');
  await page.waitForTimeout(1000);
  const widths = await imgs.evaluateAll((els) => els.map((e) => e.complete ? e.naturalWidth : 0));
  assert.equal(widths.length, 3);
  assert.ok(widths.every((w) => w > 0), `broken images: ${JSON.stringify(widths)}`);
});

test('Refine Parameters returns to the quiz form, not a stuck spinner', { skip }, async () => {
  await page.getByRole('button', { name: /refine parameters/i }).click();
  // back on the quiz (same step, settings kept), not on the loading screen
  await page.getByRole('button', { name: /execute search/i }).waitFor({ timeout: 5000 });
});

test('the app only calls the configured API', { skip }, async () => {
  const apiFailures = failedRequests.filter((u) => /\/(inventory|match)\b/.test(u));
  assert.deepEqual(apiFailures, []);
});
