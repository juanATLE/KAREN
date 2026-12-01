---
paths:
  - "frontend/**/*"
---

# Reglas frontend
- Lee `specs/04-frontend.md` antes de crear o cambiar una vista.
- Todo acceso a datos pasa por `src/api.ts`; nunca `fetch` sueltos en componentes.
- Tipos generados desde `contracts/openapi.yaml` (openapi-typescript); no inventar campos.
- Cada vista maneja estados: cargando, error, vacío.
- Respeta la tabla de lenguaje de 04-frontend.md en todo texto visible.
- Si una respuesta trae `"mock": true`, muestra la etiqueta "demo" solo en desarrollo.
