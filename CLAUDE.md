# Agente de Eficiencia Energética — HackCIS 2026 (track Energía, sponsor Zeia)

## Qué construimos
Web + chatbot para un **gerente general sin formación técnica** (cadena de ~300 sedes, ~S/ 50 000/mes).
Cruza unifilar + CSV de consumo + recibos de UNA tienda (Tiendas Peruanas – Salaverry, abr–set 2026)
y entrega 3–5 recomendaciones de ahorro **en soles**, con acción concreta y responsable.
El jurado premia: claridad para no técnicos, uso real de los patrones de los datos, simplicidad.

## Cómo trabajamos: Spec-Driven Development
- Las specs en `specs/` y el contrato `contracts/openapi.yaml` son la fuente de verdad.
- Antes de programar algo, lee la spec que le corresponde. Si la tarea no está especificada,
  propón primero el cambio a la spec y espera confirmación.
- Si cambias `contracts/openapi.yaml`, actualiza en el mismo cambio el mock en `mocks/`
  y el backend, y corre los tests de contrato.
- Mapa de specs: 00-producto (alcance, aceptación) · 01-datos (reglas eléctricas) ·
  02-hallazgos (fórmulas H1–H8) · 03-agente (herramientas, prompt) · 04-frontend (vistas,
  lenguaje) · 05-plan (roles, fases).

## Comandos
- Backend: `cd backend && uvicorn main:app --reload` → http://localhost:8000/docs
- Tests de contrato: `cd backend && pytest -q` (deben pasar antes de cada push)
- Instalar: `pip install -r backend/requirements.txt`

## Datos (en `data/`, nunca se suben a git)
- CSV: 4,5 M filas, 1/minuto, ~17 puntos (columnas Tablero + Punto de Medición).
  Energía en **contadores acumulados**: consumo = diferencia entre lecturas por punto.
  Usar polars o duckdb, nunca pandas sobre el archivo completo. THD ≈ 95 % NA: ignorar.
- Recibos: Kallpa, cliente libre, potencia contratada 686 kW. Precio de energía subió de
  ~39 a ~128 US$/MWh (abr → set) con consumo −6 %. Demanda coincidente ≈ 18:45–19:00.
  Exceso de reactiva S/ 800–1 300/mes.
- Unifilar: PDF vectorial → texto con coordenadas → JSON revisado a mano.

## Reglas eléctricas que no se negocian
- Nunca sumar medidor general + submedidores (doble conteo).
- Horas punta 18:00–23:00. Reactiva facturable = kVArh − 0,30 × kWh.
- Tipo de cambio y horario de la tienda son parámetros, nunca constantes enterradas.
- Toda cifra mostrada declara sus supuestos.

## Reglas para el producto
- El LLM explica, **no calcula**: toda cifra sale de una función del backend.
- Lenguaje para el gerente: soles (no kWh), "aire acondicionado" (no chiller/HVAC),
  "cargo por mal uso de energía" (no reactiva), "pico de las 7 pm" (no demanda coincidente).
- Simplicidad sobre cantidad de pantallas.

## Código
- Python 3.12, FastAPI, tipado con type hints. Funciones de hallazgos puras y testeables.
- Nombres en español en dominio (hallazgo, tablero, recibo); en inglés solo lo técnico estándar.
- Commits pequeños en ramas `front/`, `back/`, `data/`. Nunca trabajar en `main`.

## Seguridad
- Repositorio privado durante la hackathon. No subir CSV, PDF, DWG, DXF ni `.env`.
- Los recibos son de un cliente real: no copiar cifras nuevas a archivos versionados sin acuerdo del equipo.
