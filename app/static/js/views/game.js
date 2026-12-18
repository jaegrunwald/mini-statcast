// @ts-check
// #/games/:gamePk  -> game info and one row per pitcher.

import { getGameSummary } from "../api.js";
import { renderTable } from "../components/table.js";
import { h } from "../dom.js";
import { playerName } from "../format.js";
import { navigate } from "../router.js";

/**
 * The pitcher table's columns. Adding a stat to the page is one line here.
 * TODO: add pitches, balls, strikes, whiffs, batters_faced (label "BF"),
 *       strikeouts ("K") and walks ("BB"), each with numeric: true.
 *
 * @type {import("../components/table.js").Column<import("../api.js").PitcherLine>[]}
 */
const COLUMNS = [
  { key: "full_name", label: "Pitcher", render: (p) => playerName(p.full_name, p.player_id) },
  { key: "pitches", label: "Pitches", numeric: true },
  { key: "balls", label: "Balls", numeric: true },
  { key: "strikes", label: "Strikes", numeric: true },
  { key: "whiffs", label: "Whiffs", numeric: true },
  { key: "batters_faced", label: "BF", numeric: true },
  { key: "strikeouts", label: "K", numeric: true },
  { key: "walks", label: "BB", numeric: true },
];

/**
 * TODO:
 *   1. const game = await getGameSummary(ctx.params.gamePk, ctx.signal)
 *      (no try/catch: the router shows errors, including the API's 404 message)
 *   2. Return a <section> holding:
 *        - a heading: `${game.away_team} @ ${game.home_team}`
 *        - a line with game.game_date and game.total_pitches
 *        - renderTable({ columns: COLUMNS, rows: game.pitchers, onRowClick })
 *   3. onRowClick(p): navigate(`/pitchers/${p.player_id}?game=${game.game_pk}`)
 *      Passing ?game= lets the arsenal page link back here.
 *
 * @param {import("../router.js").ViewContext} ctx
 * @returns {Promise<HTMLElement>}
 */
export async function render(ctx) {
  const game = await getGameSummary(ctx.params.gamePk, ctx.signal);
  return h("section", {},
    h("h1", {}, `${game.away_team} @ ${game.home_team}`),
    h("p", { class: "message" },
      `${game.game_date} · ${game.total_pitches} pitches · click a pitcher to see their arsenal`),
    renderTable({
      columns: COLUMNS,
      rows: game.pitchers,
      onRowClick: (p) => navigate(`/pitchers/${p.player_id}?game=${game.game_pk}`),
    }),
  );
}
