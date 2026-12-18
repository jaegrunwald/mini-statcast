// @ts-check
// A tiny element builder, so views read like the HTML they produce:
//
//   h("a", { href: "#/", class: "back" }, "← Back")
//   h("ul", {}, h("li", {}, "one"), h("li", {}, "two"))
//
// Text is always inserted with textContent, never innerHTML. Player names come
// from a CSV, so a name like "<img onerror=...>" must show as text, not run.

/**
 * @typedef {Node | string | number | null | undefined | false} Child
 */

/**
 * TODO:
 *   1. document.createElement(tag)
 *   2. For each [name, value] in props:
 *        - a name starting with "on" (onclick): addEventListener(name.slice(2), value)
 *        - otherwise: setAttribute(name, value), skipping null and false
 *   3. For each child (flatten nested arrays with .flat()):
 *        - skip null, undefined and false, so `cond && h(...)` works
 *        - a Node: append it as it is
 *        - anything else: append document.createTextNode(String(child))
 *   4. Return the element.
 *
 * @param {string} tag
 * @param {Record<string, any>} [props]
 * @param {...(Child | Child[])} children
 * @returns {HTMLElement}
 */
export function h(tag, props = {}, ...children) {
    // 1. Make the element, e.g. <p>
  const el = document.createElement(tag);

  // 2. Props: event handlers or attributes
  for (const [name, value] of Object.entries(props)) {
    if (name.startsWith("on")) {
      el.addEventListener(name.slice(2), value); // onclick -> "click"
    } else if (value !== null && value !== false) {
      el.setAttribute(name, value);              // class="x", href="#/"
    }
  }

  // 3. Children: elements are added as they are; anything else becomes text
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    el.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }

  // 4. Hand back the finished element
  return el;
}
