# 05 · Plan y trabajo en paralelo

## Roles
| Rol | Responsable | Dueño de |
|---|---|---|
| Datos | ___ | pipeline CSV, validación vs recibo (01-datos) |
| Eléctrico / negocio | Juan | recibos, reglas tarifarias, hallazgos H1–H5, pitch |
| Backend + agente | ___ | FastAPI, reemplazo mock → real, chat y herramientas |
| Frontend | ___ (+ ___) | vistas 1–3 y chat contra el contrato |

## Fases
| Fase | Qué | Quién | Depende de |
|---|---|---|---|
| F0 | Congelar contrato v1 + mocks (este repo) | todos, 1 h | — |
| F1 | Frontend completo contra mocks | Frontend | F0 |
| F1 | Pipeline CSV + validación vs recibos | Datos | F0 |
| F1 | `recibos.csv` + `unifilar.json` revisado | Eléctrico | F0 |
| F2 | Hallazgos H1–H5 con datos reales | Datos + Eléctrico | F1 datos |
| F2 | Agente con herramientas sobre mocks | Backend | F0 |
| F3 | Reemplazar mocks por datos reales endpoint por endpoint | Backend | F2 |
| F4 | Ensayo de demo + respaldo offline + pitch | todos | F3 |

F1 y F2 corren **en paralelo**: el frontend nunca espera al backend.

## Reglas de Git
- `main` siempre corre. Ramas: `front/...`, `back/...`, `data/...`.
- Un PR que cambie `contracts/openapi.yaml` debe cambiar también el mock y pedir revisión
  de un integrante del otro lado (front ↔ back).
- Commits de spec antes que commits de código.

## Definición de "terminado" por endpoint
1. Devuelve JSON válido según el contrato.
2. `"mock": false`.
3. Las cifras cuadran con la validación (A3) o declaran sus supuestos.
4. El frontend lo muestra sin cambios.

## Pendientes a confirmar con Zeia
- [ ] Horario de atención de la tienda. (Se infirió 23:00–07:00 como ventana nocturna a partir
      del propio perfil de consumo para H3; falta confirmar el horario real.)
- [x] Unidad de `Potencia activa total`: **ni kW ni W, es MW** para casi todos los puntos del CSV
      (confirmado comparando contra el contador de energía Ea — ver D2). Excepción: los medidores
      de TD-A1 a TD-A4 (alumbrado) y TD-FE sí reportan directo en kW. El pipeline aplica el factor
      por punto. Confirmar con Zeia si hay más medidores con esta inconsistencia fuera de este CSV.
- [ ] Cómo se fija el precio de energía del contrato con Kallpa.
- [ ] ¿Se permiten llamadas a APIs externas (LLM) en la solución?
