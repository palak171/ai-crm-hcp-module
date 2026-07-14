const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const response = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(`${response.status} ${response.statusText}: ${body}`);
  }
  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  listHcps: (q) => request(`/hcps${q ? `?q=${encodeURIComponent(q)}` : ""}`),
  getHcp: (id) => request(`/hcps/${id}`),
  listInteractions: (hcpId) =>
    request(`/interactions${hcpId ? `?hcp_id=${hcpId}` : ""}`),
  createInteraction: (payload) =>
    request("/interactions", { method: "POST", body: JSON.stringify(payload) }),
  updateInteraction: (id, payload) =>
    request(`/interactions/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  sendChatMessage: (threadId, message) =>
    request("/chat", {
      method: "POST",
      body: JSON.stringify({ thread_id: threadId, message }),
    }),
  resetChatThread: (threadId) =>
    request(`/chat/${threadId}`, { method: "DELETE" }),
};
