import axios from "axios";

// The API is on the same address as the website: vercel.json passes /api on to Render, and
// vite.config.ts does it on a laptop. Safari throws away login cookies from another address.
export const api = axios.create();

// Many requests can find out at the same moment that the session ran out.
// They all wait for this one refresh.
let refreshing: Promise<unknown> | null = null;

const NEVER_REFRESH = ["/api/auth/login", "/api/auth/refresh", "/api/auth/logout"];

api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config;
    const url: string = original?.url ?? "";
    if (error.response?.status === 401 && !original._retry && !NEVER_REFRESH.some((path) => url.includes(path))) {
      original._retry = true;
      try {
        refreshing ??= api.post("/api/auth/refresh").finally(() => { refreshing = null; });
        await refreshing;
        return api(original);
      } catch {
        // "me" only asks who is here. On the public pages nobody is, and that is fine.
        const publicPage = url.includes("/api/auth/me") || url.includes("/case-preview/");
        if (!publicPage && window.location.pathname !== "/login") window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);
