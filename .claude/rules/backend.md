---
paths:
  - "backend/**/*"
  - "mocks/**/*"
  - "contracts/**/*"
---

# Reglas backend y datos
- Lee `specs/01-datos.md` y `specs/02-hallazgos.md` antes de tocar cálculos.
- Cada endpoint debe validar contra `contracts/openapi.yaml`; corre `pytest -q` al terminar.
- Al pasar un endpoint de mock a real: misma forma de JSON y `"mock": false`.
- Hallazgos = funciones puras `datos -> dict` con test propio y rango de ahorro, no un valor único.
- Lee el CSV con polars o duckdb en modo lazy; agrega antes de cargar en memoria.
