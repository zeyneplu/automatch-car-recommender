// Where the FastAPI backend lives. Set VITE_API_URL at build/dev time to change it,
// e.g. `VITE_API_URL=http://localhost:9000 npm run dev`.
const DEFAULT_API = 'http://localhost:8000';

export function apiBase(value) {
  return (value || DEFAULT_API).replace(/\/+$/, '');
}

export const API_BASE = apiBase(import.meta.env?.VITE_API_URL);

// Shown when a car photo is missing (the repo ships no car photos yet).
export const FALLBACK_IMAGE = '/cars/placeholder.svg';

// <img onError={showFallbackImage}>: swap a broken image for the placeholder, once.
export function showFallbackImage(event) {
  const img = event.currentTarget;
  if (!img.src.endsWith(FALLBACK_IMAGE)) img.src = FALLBACK_IMAGE;
}
