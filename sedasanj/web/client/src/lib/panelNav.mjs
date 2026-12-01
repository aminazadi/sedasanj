// Which sidebar item a location belongs to, and what the mobile header calls the page.
// Pure (no React, no browser APIs) so the client tests can pin the matching rules directly.

/** Query parameters that only arrange the current view; they never change which page is shown. */
const VIEW_PARAMS = ["page", "page_size", "tab"];

function visibleSearch(search) {
  const visible = new URLSearchParams();
  for (const [key, value] of new URLSearchParams(search ?? "")) {
    if (!VIEW_PARAMS.includes(key)) visible.append(key, value);
  }
  return visible;
}

/** `/calls` matches `/calls` and `/calls/123`, but never `/calls-archive` or `/meetings/[id]`. */
function coversPath(targetPath, pathname) {
  return targetPath === pathname || (targetPath !== "/" && pathname.startsWith(`${targetPath}/`));
}

/** True when the location carries every value the item's query asks for (extra filters are allowed). */
function paramsMatch(query, search) {
  const wanted = new URLSearchParams(query);
  const actual = new URLSearchParams(search);
  for (const key of wanted.keys()) if (wanted.get(key) !== actual.get(key)) return false;
  return true;
}

/**
 * The active menu item for a location, or `null` when none is.
 *
 * React Router's own `isActive` ignores the query string, so `/meetings` and
 * `/meetings?output_type=counseling` both matched on `/meetings` and the first always won.
 *
 * A category item (`/meetings?output_type=…`) names its page by its own query, so the category stays
 * marked while the user filters that page, pages through it, or both. A plain item (`/calls`) is the
 * unfiltered list: it matches only when nothing but `?page=` or `?page_size=` is in the URL. A page
 * whose `output_type` belongs to no item is still a category page, so nothing is marked rather than
 * the general list pretending to be it.
 */
export function activeNavTarget(targets, pathname, search) {
  const typed = targets.find((target) => {
    const [path, query] = target.split("?");
    return query !== undefined && coversPath(path, pathname) && paramsMatch(query, search);
  });
  if (typed) return typed;
  const plain = targets.find((target) => !target.includes("?") && coversPath(target, pathname));
  // A single page now hosts every session output, so its tab changes (output_type) do not deselect
  // the page itself; real filters still leave it unmarked.
  const remaining = new URLSearchParams(search ?? "");
  for (const key of [...VIEW_PARAMS, "output_type"]) remaining.delete(key);
  return remaining.toString() === "" ? plain ?? null : null;
}

/**
 * The page title of a location: its own name when one is listed for it, else the label of the item
 * it lands on. `overrides` carries names that are not menu items — the account's pages, or the
 * organization's Jalase-Negar categories — and wins over an item, being the more specific name.
 */
export function pageTitleFor(pathname, search, labels, overrides = {}) {
  const all = [...Object.keys(labels), ...Object.keys(overrides)];
  const landing = activeNavTarget(all, pathname, search) ?? activeNavTarget(all, pathname, "");
  return landing ? (overrides[landing] ?? labels[landing]) : "پنل کاربری";
}
