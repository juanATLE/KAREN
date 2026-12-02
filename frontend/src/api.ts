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

export const TIENDA_DEMO = "salaverry";

/** Tienda activa (specs/07-multitienda.md). Las vistas se remontan al cambiarla. */
let tiendaActual = TIENDA_DEMO;
export function setTiendaActual(id: string) {
  tiendaActual = id;
}
export function getTiendaActual() {
  return tiendaActual;
}

function conTienda(path: string) {
  // Los endpoints del asistente (/tiendas/...) ya llevan el id en la ruta.
  if (path.startsWith("/tiendas") || tiendaActual === TIENDA_DEMO) return path;
  return `${path}${path.includes("?") ? "&" : "?"}tienda=${encodeURIComponent(tiendaActual)}`;
}

/** Error con el mensaje del backend (`detail` de FastAPI) para mostrarlo tal cual. */
export class ApiError extends Error {
  status: number;
  constructor(status: number, mensaje: string) {
    super(mensaje);
    this.status = status;
  }
}

async function leer<T>(r: Response, path: string): Promise<T> {
  if (!r.ok) {
    let mensaje = `${r.status} ${path}`;
    try {
      const cuerpo = await r.json();
      if (typeof cuerpo.detail === "string") mensaje = cuerpo.detail;
    } catch {
      /* sin cuerpo JSON */
    }
    throw new ApiError(r.status, mensaje);
  }
  return r.json();
}

export async function get<T>(path: string): Promise<T> {
  const url = MOCKS ? `/mocks/${mockFile[path] ?? path.replace(/\W/g, "_")}.json` : `${BASE}${conTienda(path)}`;
  return leer<T>(await fetch(url), path);
}

export async function post<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(`${BASE}${conTienda(path)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return leer<T>(r, path);
}

export async function put<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return leer<T>(r, path);
}

export async function borrar(path: string): Promise<void> {
  const r = await fetch(`${BASE}${path}`, { method: "DELETE" });
  if (r.status !== 204) await leer(r, path); // lanza ApiError con el detalle del backend
}

export async function subir<T>(path: string, campo: string, archivos: File[]): Promise<T> {
  const form = new FormData();
  for (const a of archivos) form.append(campo, a);
  return leer<T>(await fetch(`${BASE}${path}`, { method: "POST", body: form }), path);
}
