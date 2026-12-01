const BASE = import.meta.env.VITE_API ?? "http://localhost:8000/api";
const MOCKS = import.meta.env.VITE_USE_MOCKS === "true";

const mockFile: Record<string, string> = {
  "/resumen": "resumen",
  "/hallazgos": "hallazgos",
  "/unifilar": "unifilar",
  "/recibos": "recibos",
  "/recibos/2026-09": "recibo_2026-09",
  "/tableros/TF-AA/perfil": "perfil_TF-AA",
};

export async function get<T>(path: string): Promise<T> {
  const url = MOCKS ? `/mocks/${mockFile[path] ?? path.replace(/\W/g, "_")}.json` : `${BASE}${path}`;
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${r.status} ${path}`);
  return r.json();
}

export async function post<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`${r.status} ${path}`);
  return r.json();
}
