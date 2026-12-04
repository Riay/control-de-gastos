/** Cliente HTTP: sesión por cookie + token CSRF (mismo origen, ver ADR-0004). */

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly fields: Record<string, string[] | string> = {},
  ) {
    const first = Object.values(fields)[0];
    super(Array.isArray(first) ? first[0] : (first ?? `Error ${status}`));
  }
}

function csrfToken(): string {
  return document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/)?.[1] ?? "";
}

export async function api<T>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const { json, headers, ...rest } = init;
  const method = (rest.method ?? "GET").toUpperCase();
  const res = await fetch(`/api${path}`, {
    credentials: "same-origin",
    ...rest,
    headers: {
      Accept: "application/json",
      ...(json !== undefined ? { "Content-Type": "application/json" } : {}),
      ...(method !== "GET" ? { "X-CSRFToken": csrfToken() } : {}),
      ...headers,
    },
    body: json !== undefined ? JSON.stringify(json) : rest.body,
  });
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, typeof data === "object" && data ? data : {});
  return data as T;
}
