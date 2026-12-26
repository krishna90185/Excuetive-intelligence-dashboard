export const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

// sessionStorage: tokens end with the browser tab
export const tokens = {
  get access() {
    return sessionStorage.getItem("access");
  },
  get refresh() {
    return sessionStorage.getItem("refresh");
  },
  set(pair: { access_token: string; refresh_token: string }) {
    sessionStorage.setItem("access", pair.access_token);
    sessionStorage.setItem("refresh", pair.refresh_token);
  },
  clear() {
    sessionStorage.removeItem("access");
    sessionStorage.removeItem("refresh");
  },
};

async function send(path: string, init: RequestInit): Promise<Response> {
  const headers = new Headers(init.headers);
  if (tokens.access) headers.set("Authorization", `Bearer ${tokens.access}`);
  if (init.body) headers.set("Content-Type", "application/json");
  try {
    return await fetch(`${BASE_URL}${path}`, { ...init, headers, cache: "no-store" });
  } catch {
    throw new ApiError(0, "Backend unreachable");
  }
}

async function request(path: string, init: RequestInit = {}): Promise<Response> {
  let response = await send(path, init);
  if (response.status === 401 && tokens.refresh && !path.endsWith("/auth/login")) {
    const renewed = await send("/api/v1/auth/refresh", {
      method: "POST",
      body: JSON.stringify({ refresh_token: tokens.refresh }),
    });
    if (renewed.ok) {
      tokens.set(await renewed.json());
      response = await send(path, init);
    } else tokens.clear();
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : response.statusText;
    throw new ApiError(response.status, detail);
  }
  return response;
}

/** GET a backend path. Status 0 means the backend could not be reached. */
export async function apiGet<T>(path: string): Promise<T> {
  return (await (await request(path)).json()) as T;
}

export async function apiPost<T>(path: string, body?: unknown): Promise<T> {
  const init = { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) };
  return (await (await request(path, init)).json()) as T;
}

export async function apiDownload(path: string): Promise<void> {
  const response = await request(path);
  const name = /filename="([^"]+)"/.exec(response.headers.get("content-disposition") ?? "")?.[1];
  const link = document.createElement("a");
  link.href = URL.createObjectURL(await response.blob());
  link.download = name ?? "report";
  link.click();
  URL.revokeObjectURL(link.href);
}
