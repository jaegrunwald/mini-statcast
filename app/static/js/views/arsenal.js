// @ts-check
// #/pitchers/:playerId?game=824660&hand=L  -> one pitcher's arsenal.

import { getArsenal, getBatters } from "../api.js";
import { renderTable } from "../components/table.js";
import { h } from "../dom.js";
import { num, pct, playerName, rate } from "../format.js";
import { message } from "../router.js";

/**
 * A mix % bar: a grey track with a filled span whose width is the percentage,
 * followed by the percentage as text.
 *
 * @param {number} value
 * @returns {Node}
 */
function mixBar(value) {
  return h("span", { class: "mix" },
    h("span", { class: "bar" }, h("span", { style: `width: ${value}%` })),
    ` ${pct(value)}`,
  );
}

/**
 * The arsenal table's columns. Mix % is drawn as a bar. Whiff % shows "—" when
 * a pitch drew no swings, which is different from 0.0% (swings, no whiffs).
 *
 * @type {import("../components/table.js").Column<import("../api.js").PitchTypeStats>[]}
 */
const COLUMNS = [
  { key: "pitch_type", label: "Pitch", render: (p) => p.pitch_name ?? p.pitch_type },
  { key: "pitches", label: "Pitches", numeric: true },
  { key: "mix_pct", label: "Mix", render: (p) => mixBar(p.mix_pct) },
  { key: "avg_velocity", label: "Velo (mph)", numeric: true, format: (v) => num(v, 1) },
  { key: "avg_spin", label: "Spin (rpm)", numeric: true, format: (v) => num(v, 0) },
  { key: "swings", label: "Swings", numeric: true },
  { key: "whiffs", label: "Whiffs", numeric: true },
  { key: "whiff_pct", label: "Whiff %", numeric: true, format: pct },
];

/**
 * Columns for the batters-faced table. Rates show "—" when there are no at bats.
 *
 * @type {import("../components/table.js").Column<import("../api.js").BatterLine>[]}
 */
const BATTER_COLUMNS = [
  { key: "full_name", label: "Batter", render: (b) => playerName(b.full_name, b.player_id) },
  { key: "bats", label: "Bats" },
  { key: "plate_appearances", label: "PA", numeric: true },
  { key: "at_bats", label: "AB", numeric: true },
  { key: "hits", label: "H", numeric: true },
  { key: "doubles", label: "2B", numeric: true },
  { key: "home_runs", label: "HR", numeric: true },
  { key: "walks", label: "BB", numeric: true },
  { key: "strikeouts", label: "K", numeric: true },
  { key: "avg", label: "AVG", numeric: true, format: rate },
  { key: "obp", label: "OBP", numeric: true, format: rate },
  { key: "slg", label: "SLG", numeric: true, format: rate },
  { key: "pitches", label: "Pitches", numeric: true },
];

/**
 * The All / vs L / vs R links. These are links, not buttons, so the choice lives
 * in the URL and refresh or back keeps it. Each link copies the current query
 * (keeping ?game=) and sets or removes "hand". The current option gets
 * aria-current="page", which both screen readers and the CSS use.
 *
 * @param {string} playerId
 * @param {URLSearchParams} query
 * @returns {HTMLElement}
 */
function handToggle(playerId, query) {
  const current = query.get("hand");
  /** @type {[string, "L" | "R" | null][]} */
  const options = [["All", null], ["vs L", "L"], ["vs R", "R"]];
  return h("nav", { class: "hand-toggle", "aria-label": "Batter hand" },
    options.map(([label, hand]) => {
      const next = new URLSearchParams(query); // a copy, so ?game= is kept
      if (hand) next.set("hand", hand);
      else next.delete("hand");
      const qs = next.toString();
      return h("a", {
        href: `#/pitchers/${playerId}${qs ? `?${qs}` : ""}`,
        "aria-current": hand === current ? "page" : null,
      }, label);
    }),
  );
}

/**
 * The pitcher's page: arsenal and batters faced, loaded in parallel and both
 * filtered by ?hand=. A back link appears when ?game= says where we came from.
 * A known pitcher can have no pitches against one hand, so empty results show
 * a message instead of an empty table.
 *
 * @param {import("../router.js").ViewContext} ctx
 * @returns {Promise<HTMLElement>}
 */
export async function render(ctx) {
  const hand = /** @type {"L" | "R" | null} */ (ctx.query.get("hand"));
  // Both requests at once: the page waits for the slower one, not the sum of both.
  const [data, faced] = await Promise.all([
    getArsenal(ctx.params.playerId, hand, ctx.signal),
    getBatters(ctx.params.playerId, hand, ctx.signal),
  ]);
  const game = ctx.query.get("game");
  return h("section", {},
    game && h("a", { class: "back", href: `#/games/${game}` }, "← Back to game"),
    h("h1", {}, playerName(data.full_name, data.player_id)),
    handToggle(ctx.params.playerId, ctx.query),
    h("p", { class: "message" }, `${data.total_pitches} pitches`),
    data.arsenal.length
      ? renderTable({ columns: COLUMNS, rows: data.arsenal })
      : message("No pitches for this filter."),
    h("h2", {}, "Batters faced"),
    faced.batters.length
      ? renderTable({ columns: BATTER_COLUMNS, rows: faced.batters })
      : message("No batters for this filter."),
    faced.batters.length > 0 &&
      message("Small samples: a single game is only a few plate appearances per batter."),
  );
}
