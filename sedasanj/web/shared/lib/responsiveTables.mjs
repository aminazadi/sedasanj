/**
 * Mobile-friendly data tables.
 *
 * Every data table keeps its real <table> markup for desktop, and on narrow
 * screens CSS turns each row into a labelled card. The labels come from the
 * table's own <thead> so no page has to repeat them: this module copies each
 * header caption into `data-label` on the matching `tbody` cells and marks the
 * table with `.table-cards`.
 *
 * The enhancer watches the document so rows and tables rendered later (after
 * pagination, filtering or a dialog opens) are labelled too.
 */

const TABLE_SELECTOR = "table";
const SKIP_SELECTOR = ".markdown-content, .rich-content, .document-content, [data-responsive-tables='off']";

function normalize(text) {
  return (text ?? "").replace(/\s+/g, " ").trim();
}

/** Header captions of a table, one per column, taken from its last header row. */
export function headerLabels(table) {
  const head = table?.tHead;
  if (!head || head.rows.length === 0) return [];
  const row = head.rows[head.rows.length - 1];
  return Array.from(row.cells).map((cell) => normalize(cell.textContent) || normalize(cell.getAttribute("aria-label")));
}

/**
 * Copy header captions into `data-label` on every body cell.
 * Cells spanning several columns get an empty label so they render as one block.
 */
export function enhanceResponsiveTable(table) {
  if (!table || table.closest(SKIP_SELECTOR)) return;
  const labels = headerLabels(table);
  if (labels.length === 0) return;
  const bodies = table.tBodies;
  for (let b = 0; b < bodies.length; b += 1) {
    const rows = bodies[b].rows;
    for (let r = 0; r < rows.length; r += 1) {
      const cells = rows[r].cells;
      let index = 0;
      for (let c = 0; c < cells.length; c += 1) {
        const cell = cells[c];
        const span = cell.colSpan || 1;
        const label = span > 1 ? "" : (labels[index] ?? "");
        if (cell.getAttribute("data-label") !== label) cell.setAttribute("data-label", label);
        index += span;
      }
    }
  }
  if (!table.classList.contains("table-cards")) table.classList.add("table-cards");
}

/**
 * Enhance all data tables now and whenever the DOM changes.
 * Returns a function that stops watching.
 */
export function installResponsiveTables(doc = typeof document === "undefined" ? null : document) {
  if (!doc || !doc.body) return () => {};
  const enhanceAll = () => {
    const tables = doc.querySelectorAll(TABLE_SELECTOR);
    for (let i = 0; i < tables.length; i += 1) enhanceResponsiveTable(tables[i]);
  };
  enhanceAll();
  let scheduled = false;
  const schedule = () => {
    if (scheduled) return;
    scheduled = true;
    const run = () => {
      scheduled = false;
      enhanceAll();
    };
    if (typeof queueMicrotask === "function") queueMicrotask(run);
    else Promise.resolve().then(run);
  };
  const observer = new MutationObserver(schedule);
  observer.observe(doc.body, { childList: true, subtree: true, characterData: true });
  return () => observer.disconnect();
}
