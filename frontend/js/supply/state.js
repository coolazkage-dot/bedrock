// Shared state for the SUPPLY page: compare list, saved list, selected project.
const load = (key, fallback) => {
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback; } catch { return fallback; }
};
const save = (key, value) => {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* storage can be full or blocked */ }
};

export const state = {
  compare: load("bedrock.supply.compare", []),
  saved: load("bedrock.supply.saved", []),
  projectId: load("bedrock.supply.project", null),
  filters: {},
  results: [],
  activeTab: "marketplace",
};

export function toggleCompare(id) {
  const index = state.compare.indexOf(id);
  if (index >= 0) state.compare.splice(index, 1);
  else if (state.compare.length < 4) state.compare.push(id);
  save("bedrock.supply.compare", state.compare);
  return state.compare.includes(id);
}

export function setProject(id) {
  state.projectId = id;
  save("bedrock.supply.project", id);
}
