// @ts-check
// Display helpers, shared by every view. Pure functions: easy to test later
// with `node --test`.

/** What the page shows for a missing value. */
export const DASH = "—";

/**
 * A number with a fixed number of decimals, or DASH for null.
 * TODO: num(94.12, 1) -> "94.1", num(2092, 0) -> "2092", num(null) -> "—"
 *
 * @param {number | null | undefined} value
 * @param {number} [digits]
 * @returns {string}
 */
export function num(value, digits = 0) {
  return value == null ? DASH : value.toFixed(digits);}

/**
 * A percentage with one decimal, or DASH for null.
 * TODO: pct(27.1) -> "27.1%", pct(0) -> "0.0%", pct(null) -> "—"
 * Careful: 0 is a real value (swings but no whiffs). Only null means "no data".
 *
 * @param {number | null | undefined} value
 * @returns {string}
 */
export function pct(value) {
  return value == null ? DASH : `${value.toFixed(1)}%`;
}

/**
 * A player's name, falling back to their ID when the name is unknown.
 * TODO: playerName("Buehler, Walker", 621111) -> "Buehler, Walker"
 *       playerName(null, 621111)              -> "Player 621111"
 *
 * @param {string | null} name
 * @param {number} id
 * @returns {string}
 */
export function playerName(name, id) {
  return name ?? `Player ${id}`;
}
