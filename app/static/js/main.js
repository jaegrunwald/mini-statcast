// @ts-check
// Startup: connects the modules together. To add a page, write a view in
// views/ and add one line to `routes`.

import { renderHealth } from "./components/health.js";
import { startRouter } from "./router.js";
import * as arsenal from "./views/arsenal.js";
import * as game from "./views/game.js";
import * as home from "./views/home.js";

/** @type {import("./router.js").Route[]} */
const routes = [
  { pattern: "/", render: home.render },
  { pattern: "/games/:gamePk", render: game.render },
  { pattern: "/pitchers/:playerId", render: arsenal.render },
];

const outlet = document.getElementById("app");
const badge = document.getElementById("health");
if (!outlet || !badge) throw new Error("index.html is missing #app or #health");

startRouter(outlet, routes);
renderHealth(badge);
