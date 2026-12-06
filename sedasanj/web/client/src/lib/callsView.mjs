export function callsView(params) {
  return params.get("view") === "table" ? "table" : "playlist";
}

export function withCallsView(params, view) {
  const next = new URLSearchParams(params);
  if (view === "table") next.set("view", "table");
  else next.delete("view");
  return next;
}

export function callsFiltersKey(params) {
  const filters = new URLSearchParams(params);
  for (const key of ["view", "call", "page", "page_size"]) filters.delete(key);
  filters.sort();
  return filters.toString();
}

export function selectedPlaylistIndex(items, selectedId) {
  return Math.max(0, items.findIndex((item) => item.id === selectedId));
}

export function canQueueCall(call) {
  return call.call_type === "answered" || call.call_type === "voicemail";
}

export function nextPlaylistRecording(items, index) {
  return items.slice(index + 1).find(canQueueCall);
}
