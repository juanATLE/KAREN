# Frontend

Lee primero `specs/04-frontend.md` y `contracts/openapi.yaml`.

## Arranque sugerido

```bash
npm create vite@latest . -- --template react-ts
npm install recharts
```

## Cliente API (único punto de contacto con el backend)

```ts
// src/api.ts
const BASE = import.meta.env.VITE_API ?? "http://localhost:8000/api";
const MOCKS = import.meta.env.VITE_USE_MOCKS === "true";

const mockFile: Record<string, string> = {
  "/resumen": "resumen", "/hallazgos": "hallazgos", "/unifilar": "unifilar",
  "/recibos": "recibos", "/recibos/2026-09": "recibo_2026-09",
  "/tableros/TF-AA/perfil": "perfil_TF-AA",
};

export async function get<T>(path: string): Promise<T> {
  const url = MOCKS ? `/mocks/${mockFile[path]}.json` : `${BASE}${path}`;
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${r.status} ${path}`);
  return r.json();
}

export async function post<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(`${BASE}${path}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`${r.status} ${path}`);
  return r.json();
}
```

Tipos TypeScript desde el contrato (opcional, recomendado):

```bash
npx openapi-typescript ../contracts/openapi.yaml -o src/api-types.ts
```

## Orden de trabajo
1. Vista Resumen + tarjetas de hallazgos (lo que más pesa en la demo).
2. Panel de chat con los 4 botones sugeridos.
3. Vista Recibo explicado.
4. Vista Unifilar (necesita la imagen real; usa un placeholder mientras tanto).
