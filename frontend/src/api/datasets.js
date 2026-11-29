import { request } from "./client.js";

export const getDatasets = () => request("/datasets");
export const getDatasetImages = (datasetKey, params = {}) => {
  const query = new URLSearchParams(params);
  return request(`/datasets/${encodeURIComponent(datasetKey)}/images?${query}`);
};
export const getDatasetImage = (datasetKey, imageKey, params = {}) => {
  const query = new URLSearchParams(params);
  return request(
    `/datasets/${encodeURIComponent(datasetKey)}/images/${encodeURIComponent(imageKey)}?${query}`,
  );
};
