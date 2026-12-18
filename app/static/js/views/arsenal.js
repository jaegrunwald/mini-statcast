// @ts-check
// #/pitchers/:playerId?game=824660&hand=L  -> one pitcher's arsenal.

import { getArsenal } from "../api.js";
import { renderTable } from "../components/table.js";
import { h } from "../dom.js";
import { num, pct, playerName } from "../format.js";
import { message } from "../router.js";

/**
 * A mix % bar: a grey track with a filled span whose width is the percentage.
 * TODO: h("span", { class: "bar" }, h("span", { style: `width: ${value}%` }))
 *       then show pct(value) next to it.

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
 * TODO: add pitches, mix_pct (render with mixBar), avg_velocity (num, 1 digit),
 *       avg_spin (num, 0 digits), swings, whiffs and whiff_pct (format: pct).
 *       pct shows "—" for null whiff_pct, meaning "no swings", which differs from 0.0%.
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
 * The All / vs L / vs R links. These are links, not buttons, so the choice lives
 * in the URL and refresh or back keeps it.
 *
 * TODO: for each option [label, hand] in [["All", null], ["vs L", "L"], ["vs R", "R"]]:
 *   build a copy of `query` (new URLSearchParams(query)), set or delete "hand",
 *   and make <a href={`#/pitchers/${playerId}?${copy}`}>. Give the current
 *   option aria-current="page" so the CSS can highlight it.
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
 * TODO:
 *   1. const hand = ctx.query.get("hand")   ("L", "R" or null)
 *   2. const data = await getArsenal(ctx.params.playerId, hand, ctx.signal)
 *   3. Return a <section> holding:
 *        - a back link to `#/games/${game}`, only when ctx.query has "game"
 *        - a heading with playerName(data.full_name, data.player_id)
 *        - handToggle(ctx.params.playerId, ctx.query)
 *        - a line with data.total_pitches
 *        - the table, or message("No pitches for this filter.") when
 *          data.arsenal is empty (a known pitcher can have none against one hand)
 *
 * @param {import("../router.js").ViewContext} ctx
 * @returns {Promise<HTMLElement>}
 */
export async function render(ctx) {
  const hand = /** @type {"L" | "R" | null} */ (ctx.query.get("hand"));
  const data = await getArsenal(ctx.params.playerId, hand, ctx.signal);
  const game = ctx.query.get("game");
  return h("section", {},
    game && h("a", { class: "back", href: `#/games/${game}` }, "← Back to game"),
    h("h1", {}, playerName(data.full_name, data.player_id)),
    handToggle(ctx.params.playerId, ctx.query),
    h("p", { class: "message" }, `${data.total_pitches} pitches`),
    data.arsenal.length
      ? renderTable({ columns: COLUMNS, rows: data.arsenal })
      : message("No pitches for this filter."),
  );
}
