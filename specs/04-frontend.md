# 04 · Frontend

Stack sugerido: React + Vite + Recharts (o lo que el equipo domine). Una sola página con 3 pestañas
y el chat como panel lateral.

## Vista 1 · Resumen (pantalla de inicio)
- **Número héroe:** `ahorro_anual_soles` (rango) — "Tu tienda puede ahorrar S/ 60–80 mil al año".
- Subtítulo: gasto mensual promedio y tendencia (`/api/resumen`).
- **Tarjetas de hallazgos** (`/api/hallazgos`), ordenadas por ahorro:
  semáforo (severidad) · título · ahorro S/ · acción · responsable · botón "Ver por qué".
- "Ver por qué" abre un panel con `evidencia` (gráfico) + `supuestos` + `confianza`.

## Vista 2 · Tu tienda (unifilar)
- Imagen del unifilar (`imagen_url`) con círculos superpuestos en (`x`,`y`) de cada nodo.
- Color por `estado`: rojo / amarillo / verde / gris (sin medidor).
- Click en nodo → panel: nombre simple, consumo del mes, hallazgos asociados, perfil 24 h
  (`/api/tableros/{id}/perfil`).

## Vista 3 · Tu recibo explicado
- Selector de mes (`/api/recibos`) + gráfico de barras total mensual (S/) y precio energía.
- Para el mes: lista de cargos (`concepto_simple`, monto) y, para cada uno, barra apilada
  con su reparto por tablero (`asignacion`).
- Simulador: 2–3 acciones predefinidas → POST `/api/simular` → "Ahorrarías S/ X al mes".

## Panel de chat (siempre visible)
- 4 botones de preguntas sugeridas (ver 03-agente.md).
- Las respuestas pueden traer `referencias` → al hacer click, resaltar el hallazgo o el nodo.

## Reglas de lenguaje (obligatorias)
| No decir | Decir |
|---|---|
| kWh, kW | soles (kWh solo en detalle técnico) |
| chiller, HVAC | aire acondicionado |
| energía reactiva, FP | cargo por mal uso de energía |
| demanda coincidente | pico de las 7 pm |
| HP / HFP | hora cara / hora normal |
| TG, TD, TF | nombre simple del nodo (`nombre_simple`) |

## Estados
Cada vista maneja: cargando · error ("No pudimos cargar, reintenta") · vacío.
Si la respuesta trae `"mock": true`, mostrar una etiqueta discreta "demo" (solo en desarrollo).

## Cómo arrancar sin backend real
El backend ya sirve los mocks. Si el backend no corre, copiar `mocks/` a `public/mocks/` y
usar `VITE_USE_MOCKS=true` para leer los JSON directos.
