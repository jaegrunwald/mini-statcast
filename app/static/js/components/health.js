// @ts-check
// The badge in the header: green with the pitch count, or red when the API
// says the database is unavailable (503).

import { getHealth } from "../api.js";

/**
 * className (not classList.add) replaces the whole class list, so a later
 * re-check can turn the badge from red back to green cleanly.
 *
 * Later: re-check every 30 s with setInterval.
 *
 * @param {HTMLElement} el
 */
export async function renderHealth(el) {
  try {
    const { pitches } = await getHealth();
    el.textContent = `${pitches} pitches`;
    el.className = "badge ok";
  } catch {
    // A down database shouldn't break the rest of the page
    el.textContent = "Database unavailable";
    el.className = "badge bad";
  }
}
