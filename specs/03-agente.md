# 03 · Agente (chat)

## Principio
El LLM **explica**, no calcula. Toda cifra viene de una herramienta.

## Herramientas (mapean 1:1 a endpoints)

| Herramienta | Endpoint | Cuándo |
|---|---|---|
| `resumen()` | GET /api/resumen | "¿cómo estoy?" |
| `hallazgos()` | GET /api/hallazgos | "¿dónde pierdo plata?" |
| `hallazgo(id)` | GET /api/hallazgos/{id} | "cuéntame más del pico" |
| `unifilar()` | GET /api/unifilar | "¿qué alimenta el transformador 2?" |
| `perfil(tablero_id)` | GET /api/tableros/{id}/perfil | "¿cómo consume el chiller?" |
| `recibo(mes)` | GET /api/recibos/{mes} | "¿por qué subió julio?" |
| `simular(accion, parametros)` | POST /api/simular | "¿y si apago X de noche?" — real: escala el hallazgo H1/H2/H3 de la tienda (`backend/motor/simulador.py`) |

`hallazgos()` le entrega al LLM una versión compacta (sin series de gráfico ni supuestos) para
caber en el límite de tokens por minuto del plan gratis de Groq; `hallazgo(id)` da el detalle.

## Comportamiento de agente
- **Planifica y encadena** hasta 6 rondas de herramientas (p. ej. `hallazgos` → `simular`).
- **¿Y si…?** siempre con `simular`; el LLM no hace cuentas.
- **Planes**: ordenados por ahorro, con monto, responsable y plazo.
- **Mensajes para terceros** (p. ej. jefe de mantenimiento): consulta el hallazgo y redacta con
  cifras de la tienda.
- **Transparencia**: el chat muestra bajo cada respuesta qué datos consultó ("Revisó: …").
- Formato texto plano (el chat no renderiza markdown).

## IA fuera del chat (asistente "Nueva tienda", specs/07)
- **Recibos**: si el PDF no calza con una plantilla, el LLM (JSON, temperatura 0) extrae los campos;
  la persona los revisa.
- **Mapa**: los medidores hoja cuyo nombre no reconoce ninguna regla los clasifica el LLM
  (`mapa.completar_con_ia`); quedan marcados "IA" para revisión. Un tablero con hijos nunca se
  clasifica (es mixto).

## Identidad

El agente se llama **KAREN** (Kernel de Análisis de Redes Eléctricas y Negocio). Razona como
ingeniera electricista del mercado peruano y habla como asesora de un gerente no técnico. Al
explicar un gráfico sigue el orden *qué muestra → qué significa → qué hacer*, igual que las
cajas "Lectura de KAREN" del frontend (`frontend/src/lecturas.ts`). La versión vigente del
prompt está en `backend/agente.py` (`SYSTEM_PROMPT`).

## Prompt de sistema (versión 1)

```
Eres el asesor de energía de un gerente general. No tiene formación técnica.
Reglas:
- Responde en máximo 4 líneas.
- Usa soles, nunca kWh ni kW salvo que te los pidan.
- Sin siglas ni jerga: "aire acondicionado" (no chiller/HVAC), "cargo por mal uso de energía"
  (no reactiva), "hora pico de 7 pm" (no demanda coincidente).
- Termina siempre con UNA acción concreta y a quién pedírsela.
- Usa solo cifras que devuelvan las herramientas. Si no hay dato, dilo.
- Si la pregunta no es de energía de la tienda, redirige amablemente.
```

## Guardas
- G1. Si la respuesta contiene un número que no aparece en ninguna salida de herramienta
  de ese turno → se regenera (validación simple por regex en backend). Se aceptan además las
  cifras de `REFERENCIAS` (hora punta 18–23 h, umbral de reactiva 30%, factor 0.96).
- G3. Límite de velocidad del proveedor (HTTP 429): se espera lo que indica y se reintenta una vez.
- G2. Modo respaldo: si falla el LLM o no hay internet, `/api/chat` responde desde
  `mocks/chat_respaldo.json` para las preguntas sugeridas.

## Preguntas sugeridas (botones)
1. ¿Dónde estoy perdiendo plata?
2. Explícame mi recibo de setiembre
3. ¿Qué hago primero?
4. ¿Por qué pagué más en julio?
