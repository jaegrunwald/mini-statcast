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

/**
 * @typedef {{
 *   player_id: number, full_name: string | null, bats: "L" | "R" | "S",
 *   plate_appearances: number, at_bats: number, hits: number,
 *   doubles: number, triples: number, home_runs: number, walks: number,
 *   hit_by_pitch: number, sac_flies: number, strikeouts: number,
 *   pitches: number, whiffs: number,
 *   avg: number | null, obp: number | null, slg: number | null
 * }} BatterLine
 */

/**
 * @typedef {{ player_id: number, full_name: string | null, batters: BatterLine[] }} Batters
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
 * On an error status it throws ApiError with the API's own message, so the
 * router can show "Game 999 not found". FastAPI sends {"detail": ...}; a 422's
 * detail is a list rather than a sentence, so that falls back to the status
 * text. A body that isn't JSON is tolerated rather than hiding the real error.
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
 * The game's info and one line per pitcher.
 *
 * @param {string | number} gamePk
 * @param {AbortSignal} [signal]
 * @returns {Promise<GameSummary>}
 */
export function getGameSummary(gamePk, signal) {
  return getJSON(`/games/${gamePk}/summary`, signal);
}

/**
 * "?batter_hand=L" when a hand is given, otherwise "".
 * @param {"L" | "R" | null | undefined} hand
 */
function handQuery(hand) {
  return hand ? `?${new URLSearchParams({ batter_hand: hand })}` : "";
}

/**
 * @param {string | number} playerId
 * @param {"L" | "R" | null} [hand]
 * @param {AbortSignal} [signal]
 * @returns {Promise<Arsenal>}
 */
export function getArsenal(playerId, hand, signal) {
  return getJSON(`/pitchers/${playerId}/arsenal${handQuery(hand)}`, signal);
}

/**
 * Each batter's results against this pitcher.
 * @param {string | number} playerId
 * @param {"L" | "R" | null} [hand]
 * @param {AbortSignal} [signal]
 * @returns {Promise<Batters>}
 */
export function getBatters(playerId, hand, signal) {
  return getJSON(`/pitchers/${playerId}/batters${handQuery(hand)}`, signal);
}