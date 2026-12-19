
import axios from "axios";

const API = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/",
  withCredentials: true,
  xsrfCookieName: "csrftoken",
  xsrfHeaderName: "X-CSRFToken",
});

function getCookie(name) {
  return document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${name}=`)
    )
    ?.split("=")
    .slice(1)
    .join("=");
}

export async function ensureCsrfCookie() {
  await API.get("auth/csrf/");
  if (!getCookie("csrftoken")) {
    throw new Error("CSRF cookie was not issued. Check the backend CORS and cookie configuration.");
  }
}

API.interceptors.request.use((config) => {
  const method = (config.method || "get").toLowerCase();
  if (!["get", "head", "options"].includes(method)) {
    const csrfToken = getCookie("csrftoken");
    if (csrfToken) {
      config.headers["X-CSRFToken"] = decodeURIComponent(csrfToken);
    }
  }
  return config;
});

API.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      window.dispatchEvent(new CustomEvent("tracevault:unauthenticated"));
    } else if (error.response?.status === 403) {
      window.dispatchEvent(new CustomEvent("tracevault:forbidden"));
    }
    return Promise.reject(error);
  }
);

export default API;
