// @ts-check
// Maps the URL hash to a view. The hash holds all the page's state, so refresh,
// the back button and shared links work without extra code.
//
//   #/pitchers/621111?game=824660&hand=L
//     path   = "/pitchers/621111"           matched against "/pitchers/:playerId"
//     params = { playerId: "621111" }
//     query  = URLSearchParams("game=824660&hand=L")

import { h } from "./dom.js";

/**
 * What every view's render() receives.
 * @typedef {{
 *   params: Record<string, string>,
 *   query: URLSearchParams,
 *   signal: AbortSignal
 * }} ViewContext
 */

/**
 * @typedef {{
 *   pattern: string,
 *   render: (ctx: ViewContext) => Promise<HTMLElement>
 * }} Route
 */

/**
 * Find the route whose pattern fits the path.
 *
 * TODO:
 *   Split the pattern and the path on "/". They must have the same number of
 *   parts. A pattern part starting with ":" captures that path part into
 *   params; any other part must match exactly. Return null if no route fits.
 *
 *   matchRoute(routes, "/games/824660")
 *     -> { route: <the /games/:gamePk route>, params: { gamePk: "824660" } }
 *
 * @param {Route[]} routes
 * @param {string} path
 * @returns {{ route: Route, params: Record<string, string> } | null}
 */
export function matchRoute(routes, path) {
   const pathParts = path.split("/");
  for (const route of routes) {
    const patternParts = route.pattern.split("/");
    if (patternParts.length !== pathParts.length) continue;

    /** @type {Record<string, string>} */
    const params = {};
    const matches = patternParts.every((part, i) => {
      if (part.startsWith(":")) {
        params[part.slice(1)] = decodeURIComponent(pathParts[i]); // ":gamePk" -> gamePk
        return true;
      }
      return part === pathParts[i]; // fixed parts like "games" must match exactly
    });
    if (matches) return { route, params };
  }
  return null;
}

/**
 * Go to a view, for example navigate("/games/824660").
 * TODO: set location.hash. The hashchange listener in startRouter does the rest.
 *
 * @param {string} path
 */
export function navigate(path) {
  location.hash = path;
}

/**
 * Render the view for the current hash, and again every time it changes.
 *
 * TODO, inside a `show()` function:
 *   1. Abort the previous view's AbortController and make a new one. Without
 *      this, a slow old response can overwrite the new view.
 *   2. Split location.hash (without the "#") into path and query at "?".
 *      An empty hash means "/".
 *   3. matchRoute(). If nothing matches, show a "Page not found" message.
 *   4. Show a loading message, then `await route.render({ params, query, signal })`
 *      and put the element in the outlet (`outlet.replaceChildren(element)`).
 *   5. catch: ignore AbortError (we cancelled it on purpose); show any other
 *      error's message with the "message error" class.
 *   Then call show() once now, and on every "hashchange" event.
 *
 * Errors are handled once, here, so views can just throw.
 *
 * @param {HTMLElement} outlet
 * @param {Route[]} routes
 */
export function startRouter(outlet, routes) {
  /** @type {AbortController | undefined} */
  let current;

  async function show() {
    // Cancel whatever the previous view was still loading
    current?.abort();
    const controller = new AbortController();
    current = controller;

    // "#/pitchers/621111?hand=L" -> "/pitchers/621111" and "hand=L"
    const [path, queryString = ""] = (location.hash.slice(1) || "/").split("?");
    const match = matchRoute(routes, path);
    if (!match) {
      outlet.replaceChildren(message(`Page not found: ${path}`, "error"));
      return;
    }

    outlet.replaceChildren(message("Loading…"));
    try {
      const view = await match.route.render({
        params: match.params,
        query: new URLSearchParams(queryString),
        signal: controller.signal,
      });
      if (controller.signal.aborted) return; // a newer navigation started meanwhile
      outlet.replaceChildren(view);
    } catch (error) {
      if (controller.signal.aborted) return; // we cancelled it on purpose
      outlet.replaceChildren(message(error instanceof Error ? error.message : String(error), "error"));
    }
  }

  window.addEventListener("hashchange", show);
  show();
}

/**
 * A ready-made message element, for loading text, errors and empty results.
 * @param {string} text
 * @param {"" | "error"} [kind]
 */
export function message(text, kind = "") {
  return h("p", { class: `message ${kind}`.trim() }, text);
}
