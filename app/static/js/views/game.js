// @ts-check
// #/games/:gamePk  -> game info and one row per pitcher.

import { getGameSummary } from "../api.js";
import { renderTable } from "../components/table.js";
import { h } from "../dom.js";
import { playerName } from "../format.js";
import { navigate } from "../router.js";

/**
 * The pitcher table's columns. Adding a stat to the page is one line here.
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
 * The game's page: matchup, date, total pitches and one row per pitcher.
 * There's no try/catch: the router shows errors, including the API's 404.
 * Clicking a pitcher opens their page with ?game= so it can link back here.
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
