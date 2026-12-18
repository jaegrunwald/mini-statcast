// @ts-check
// #/  -> a form to open a game.

import { h } from "../dom.js";
import { navigate } from "../router.js";

/** The one real game in data/savant_data.csv. */
const DEFAULT_GAME = "824660";

/**
 * TODO:
 *   Return a <form> holding:
 *     - a heading, for example "Open a game"
 *     - <input name="gamePk" value=DEFAULT_GAME inputmode="numeric" required>
 *     - a submit <button>
 *   onsubmit: call event.preventDefault() (or the page reloads), read the
 *   input's value, and navigate(`/games/${value}`).
 *
 *   Later: replace the input with a list of games, once there's a
 *   GET /games endpoint.
 *
 * @param {import("../router.js").ViewContext} ctx
 * @returns {Promise<HTMLElement>}
 */
export async function render(ctx) {
  const input = /** @type {HTMLInputElement} */ (
    h("input", { name: "gamePk", value: DEFAULT_GAME, inputmode: "numeric", required: true, "aria-label": "Game ID" })
  );
  return h("form", {
      class: "home",
      onsubmit: (/** @type {SubmitEvent} */ event) => {
        event.preventDefault(); // stop the browser reloading the page
        navigate(`/games/${input.value.trim()}`);
      },
    },
    h("h1", {}, "Open a game"),
    input,
    h("button", { type: "submit" }, "Open"),
  );
}
