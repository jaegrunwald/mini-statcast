// @ts-check
// The only module that knows the API's URLs. If an endpoint changes, only this
// file changes. The typedefs mirror the Pydantic models in app/models.py.

/** @typedef {{ status: string, pitches: number }} Health */

/**
 * @typedef {{
 *   player_id: number, full_name: string | null, pitches: number,
 *   balls: number, strikes: number, whiffs: number,
 *   batters_faced: number, strikeouts: number, walks: number
 * }} PitcherLine
 */

/**
 * @typedef {{
 *   game_pk: number, game_date: string, home_team: string, away_team: string,
 *   total_pitches: number, pitchers: PitcherLine[]
 * }} GameSummary
 */

/**
 * @typedef {{
 *   pitch_type: string, pitch_name: string | null, pitches: number,
 *   mix_pct: number, avg_velocity: number | null, avg_spin: number | null,
 *   swings: number, whiffs: number, whiff_pct: number | null
 * }} PitchTypeStats
 */

/**
 * @typedef {{
 *   player_id: number, full_name: string | null,
 *   total_pitches: number, arsenal: PitchTypeStats[]
 * }} Arsenal
 */

/** An HTTP error, carrying the API's own `detail` message. */
export class ApiError extends Error {
  /**
   * @param {number} status
   * @param {string} detail
   */
  constructor(status, detail) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
  }
}

/**
 * Fetch a path and parse the JSON body.
 *
 * TODO:
 *   1. `await fetch(path, { signal })`
 *   2. If `!response.ok`, read the body (FastAPI sends `{"detail": ...}`) and
 *      throw `new ApiError(response.status, detail)`. A 422's detail is a list,
 *      not a string, so fall back to `response.statusText` when it isn't a string.
 *   3. Otherwise return `response.json()`.
 *
 * @param {string} path
 * @param {AbortSignal} [signal] lets the router cancel a request that is no longer needed
 * @returns {Promise<any>}
 */
async function getJSON(path, signal) {
 const response = await fetch(path, { signal });
  if (!response.ok) {
    // FastAPI errors look like {"detail": "Game 999 not found"}
    const body = await response.json().catch(() => ({}));
    const detail = typeof body.detail === "string" ? body.detail : response.statusText;
    throw new ApiError(response.status, detail);
  }
  return response.json();
}


/**
 * @param {AbortSignal} [signal]
 * @returns {Promise<Health>}
 */
export function getHealth(signal) {
  return getJSON("/health", signal);
}

/**
 * TODO: call getJSON with `/games/${gamePk}/summary`.
 *
 * @param {string | number} gamePk
 * @param {AbortSignal} [signal]
 * @returns {Promise<GameSummary>}
 */
export function getGameSummary(gamePk, signal) {
  return getJSON(`/games/${gamePk}/summary`, signal);
}

/**
 * TODO: call `/pitchers/${playerId}/arsenal`, adding `?batter_hand=L` or R only
 * when `hand` is given. `new URLSearchParams({ batter_hand: hand })` builds the
 * query string.
 *
 * @param {string | number} playerId
 * @param {"L" | "R" | null} [hand]
 * @param {AbortSignal} [signal]
 * @returns {Promise<Arsenal>}
 */
export function getArsenal(playerId, hand, signal) {
   const query = hand ? `?${new URLSearchParams({ batter_hand: hand })}` : "";
  return getJSON(`/pitchers/${playerId}/arsenal${query}`, signal);
}