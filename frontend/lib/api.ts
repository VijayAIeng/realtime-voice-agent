export function backendOrigin(): string {

  const configured = process.env.NEXT_PUBLIC_BACKEND;

  if (configured) {
    return configured;
  }

  return location.port === "3000" ? "http://127.0.0.1:8000" : location.origin;
}

export async function api<T>(path: string, method = "GET"): Promise<T> {

  const response = await fetch(`${backendOrigin()}/api/${path}`, { method });

  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`);
  }

  return response.json() as Promise<T>;
}
