// @ts-check
// A generic table. Views describe columns, and this builds the HTML, so adding
// a stat to a page is one line in that view's column list.

import { h } from "../dom.js";

/**
 * One column.
 *   key     the property to read from each row
 *   label   the header text
 *   format  optional: turns the value into text, for example pct
 *   render  optional: builds the whole cell content, for example a mix bar.
 *           Wins over format when both are given.
 *   numeric optional: right-aligns the column
 *
 * @template T
 * @typedef {{
 *   key: keyof T & string,
 *   label: string,
 *   format?: (value: any) => string,
 *   render?: (row: T) => Node | string,
 *   numeric?: boolean
 * }} Column
 */

/**
 * TODO:
 *   1. <thead>: one <th> per column, using its label.
 *   2. <tbody>: one <tr> per row. For each column, the cell is:
 *        column.render(row)                if render is given
 *        column.format(row[column.key])    if format is given
 *        row[column.key]                   otherwise
 *      Add class "num" to <th> and <td> when column.numeric is true.
 *   3. If onRowClick is given, give each <tr> class "clickable" and an
 *      onclick that calls onRowClick(row).
 *   Build it all with h(); don't write HTML strings.
 *
 *   Later: sorting fits here, by making headers clickable and re-sorting rows.
 *
 * @template T
 * @param {{
 *   columns: Column<T>[],
 *   rows: T[],
 *   onRowClick?: (row: T) => void
 * }} options
 * @returns {HTMLElement}
 */
export function renderTable({ columns, rows, onRowClick }) {
  const thead = h("thead", {},
    h("tr", {}, columns.map((c) => h("th", { class: c.numeric ? "num" : null }, c.label))),
  );
  const tbody = h("tbody", {},
    rows.map((row) =>
      h("tr", {
          class: onRowClick ? "clickable" : null,
          onclick: onRowClick ? () => onRowClick(row) : null,
        },
        columns.map((c) => h("td", { class: c.numeric ? "num" : null }, cell(c, row))),
      ),
    ),
  );
  return h("table", {}, thead, tbody);
}
  
/**
 * What goes in one cell: render() wins, then format(), then the raw value.
 * @template T
 * @param {Column<T>} column
 * @param {T} row
 * @returns {import("../dom.js").Child}
 */
function cell(column, row) {
  if (column.render) return column.render(row);
  // Cells hold API values (numbers, strings or null), which h() accepts.
  // The cast tells the type checker so, since it can't know T's value types.
  const value = /** @type {import("../dom.js").Child} */ (row[column.key]);
  return column.format ? column.format(value) : value;
}

