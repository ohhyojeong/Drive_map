import { request } from "./client.js";

export const getRuns = () => request("/runs");
export const getRunMetrics = (runId) => request(`/runs/${encodeURIComponent(runId)}/metrics`);
export const getRunMatches = (runId, params = {}) => {
  const query = new URLSearchParams(params);
  return request(`/runs/${encodeURIComponent(runId)}/matches?${query}`);
};
