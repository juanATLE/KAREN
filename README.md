# Agente de Eficiencia Energética — HackCIS 2026 · Track Energía (Zeia)

Prototipo web + chatbot que cruza **unifilar + CSV de consumo + recibos** y entrega
recomendaciones de ahorro en soles, explicadas para un gerente sin formación técnica.

## Cómo trabajamos: Spec-Driven Development

1. **La spec manda.** Nada se programa si no está en `specs/` o `contracts/`.
2. **El contrato es la frontera.** `contracts/openapi.yaml` define cada endpoint y cada JSON.
   Backend y frontend solo se hablan a través de él.
3. **Mocks primero.** `mocks/` contiene respuestas de ejemplo que cumplen el contrato.
   El backend las sirve desde el minuto 1, así el frontend nunca espera.
4. **Cambiar el contrato = acuerdo del equipo.** Si alguien necesita un campo nuevo:
   edita `openapi.yaml` + el mock correspondiente en el mismo commit y avisa en el grupo.
5. **Reemplazo progresivo.** El backend cambia cada endpoint de mock → real uno por uno,
   sin que el frontend toque nada.

## Estructura

```
specs/
  00-producto.md      problema, usuario, alcance, criterios de aceptación
  01-datos.md         fuentes, pipeline, reglas eléctricas y tarifarias
  02-hallazgos.md     catálogo de hallazgos: fórmula, entrada, salida, aceptación
  03-agente.md        herramientas del LLM, prompt, guardas
  04-frontend.md      vistas, componentes, estados, reglas de lenguaje
  05-plan.md          roles, tareas paralelas, hitos
contracts/openapi.yaml  contrato API (fuente de verdad)
mocks/*.json            respuestas de ejemplo válidas según el contrato
backend/                FastAPI — hoy sirve mocks, mañana datos reales
frontend/               web (React + Vite sugerido)
```

## Arrancar

```bash
# Backend (sirve mocks en http://localhost:8000)
cd backend && pip install fastapi uvicorn && uvicorn main:app --reload

# Ver el contrato navegable
# http://localhost:8000/docs
```

El frontend apunta a `http://localhost:8000/api`. Mientras un endpoint sea mock,
la respuesta incluye `"mock": true`.

## Licencia

MIT (requisito de la hackathon). El motor tarifario avanzado y los modelos de precio
de Nomyra **no** van en este repositorio.
