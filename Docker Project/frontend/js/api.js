/**
 * Clean REST API wrapper for communicating with the FastAPI backend.
 */
const API = {
  async request(url, options = {}) {
    const loader = document.getElementById("loadingIndicator");
    if (loader) loader.classList.add("active");

    try {
      const response = await fetch(url, {
        headers: {
          "Content-Type": "application/json",
          ...(options.headers || {}),
        },
        ...options,
      });

      const text = await response.text();
      let data = null;
      try {
        data = text ? JSON.parse(text) : null;
      } catch {
        data = text;
      }

      if (!response.ok) {
        const message =
          (data && data.detail) ||
          (typeof data === "string" ? data : "Request failed");
        throw new Error(message);
      }

      return data;
    } finally {
      if (loader) loader.classList.remove("active");
    }
  },

  get(url) {
    return this.request(url, { method: "GET" });
  },
  post(url, body) {
    return this.request(url, { method: "POST", body: JSON.stringify(body) });
  },
  put(url, body) {
    return this.request(url, { method: "PUT", body: JSON.stringify(body) });
  },
  delete(url) {
    return this.request(url, { method: "DELETE" });
  },
};
