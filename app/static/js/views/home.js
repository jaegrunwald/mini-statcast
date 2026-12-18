// @ts-check
// #/  -> a form to open a game.

import { h } from "../dom.js";
import { navigate } from "../router.js";

/** The one real game in data/savant_data.csv. */
const DEFAULT_GAME = "824660";

/**
 * The home page: a form to open a game by its ID, pre-filled with the one
 * real game. preventDefault() stops the browser reloading the page on submit.
 *
 * Later: replace the input with a list of games, once there's a
 * GET /games endpoint.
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
