// Minimal Neon Postgres client bootstrap (placeholder, not wired)

let neon;
try {
  // Optional dependency; only required when Neon is enabled
  // eslint-disable-next-line import/no-extraneous-dependencies, global-require
  neon = require('@neondatabase/serverless');
} catch (_e) {
  neon = null;
}

/**
 * Build a Neon SQL tagged template client from DATABASE_URL.
 * Returns null when not available or misconfigured (keeps runtime safe).
 */
export function getNeonClient() {
  const url = process.env.DATABASE_URL;
  if (!neon || !url) return null;
  try {
    return neon.neon(url);
  } catch (_e) {
    return null;
  }
}


