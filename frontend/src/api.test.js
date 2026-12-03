import { test } from 'node:test';
import assert from 'node:assert/strict';
import { apiBase, FALLBACK_IMAGE, showFallbackImage } from './api.js';

test('API base defaults to the local FastAPI server', () => {
  assert.equal(apiBase(undefined), 'http://localhost:8000');
  assert.equal(apiBase(''), 'http://localhost:8000');
});

test('API base comes from VITE_API_URL when set', () => {
  assert.equal(apiBase('https://api.example.test'), 'https://api.example.test');
});

test('API base drops a trailing slash so paths join cleanly', () => {
  assert.equal(apiBase('http://localhost:9000/'), 'http://localhost:9000');
});

test('a broken car image is swapped for the bundled placeholder', () => {
  const img = { src: 'http://localhost:5173/cars/accord.png' };
  showFallbackImage({ currentTarget: img });
  assert.equal(img.src, FALLBACK_IMAGE);
});

test('a broken placeholder is not swapped again (no error loop)', () => {
  const img = { src: `http://localhost:5173${FALLBACK_IMAGE}` };
  showFallbackImage({ currentTarget: img });
  assert.equal(img.src, `http://localhost:5173${FALLBACK_IMAGE}`);
});
