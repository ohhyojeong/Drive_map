const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

export async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch {
      // The response may not contain JSON.
    }
    throw new Error(detail);
  }
  return response.json();
}

export function imageFileUrl(datasetKey, imageKey) {
  return `${API_BASE}/datasets/${encodeURIComponent(datasetKey)}/images/${encodeURIComponent(imageKey)}/file`;
}
