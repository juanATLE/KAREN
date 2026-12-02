# KAREN · Plan de negocio

**KAREN** (Kernel de Análisis de Redes Eléctricas y Negocio) es un agente de IA que le dice al
gerente de una cadena de tiendas **qué equipo causa cada sol de su recibo de luz y qué hacer
mañana para pagar menos**. HackCIS 2026 · Track Energía (sponsor Zeia).

**Equipo Nomoyra:** Juan Ataco, Valentino Alvarado, Brandon Cruz, Astryd Trujillo.
Presentación: [`docs/presentacion/KAREN-Nomoyra.pdf`](presentacion/KAREN-Nomoyra.pdf).

> Las cifras de la tienda piloto salen del análisis real de los datos del reto.
> Las cifras de mercado, precios y costos son **supuestos para el pitch**; están marcados así.

---

## 1. Problema

| | |
|---|---|
| **A quién afecta** | Gerentes generales y de operaciones de cadenas con muchas sedes (retail, supermercados, farmacias). Ejemplo del reto: ~300 sedes, ~S/ 50 000 al mes en energía por sede. |
| **Qué pasa** | Pagan el recibo sin saber qué áreas o equipos lo causan. La información existe (medidores Zeia, recibos, planos), pero está en kW, kVAR y PDFs que nadie del área de negocio lee. |
| **Por qué importa** | En Tiendas Peruanas – Salaverry el recibo **subió 90% entre abril y setiembre de 2026 aunque la tienda consumió 6% menos**. Nadie lo vio venir ni sabía qué hacer. |

## 2. Solución

KAREN cruza tres fuentes que hoy están separadas:
**recibos (PDF) + consumo por medidor (CSV de Zeia) + mapa eléctrico de la tienda**.
Con ellas entrega:

1. **Cuánto puedes ahorrar**, en soles, con rango.
2. **Prioridades** ordenadas por ahorro: qué hacer, quién lo hace y para cuándo, con gráfico y una
   lectura de ingeniera electricista.
3. **Mapa de la tienda** coloreado por estado y **recibo explicado** cargo por cargo.
4. **Un agente conversacional** que responde con los datos reales, simula "¿y si…?", arma planes
   y redacta los encargos al equipo.
5. **Asistente "Nueva tienda"** en 5 pasos para incorporar cualquier sede, no solo la del reto.

### Resultado en la tienda piloto (Salaverry, abr–set 2026, datos reales)

| Hallazgo | Ahorro anual | Inversión | Acción |
|---|---|---|---|
| H1 · Pico de las 7 pm | S/ 56 900 – 85 400 | S/ 0 – 3 000 | Pre-enfriar y bajar el aire acondicionado 6:45–7:15 pm |
| H2 · Energía reactiva | S/ 11 800 – 14 400 | S/ 1 500 – 5 000 | Revisar el banco de condensadores (factor de potencia 0,79–0,84) |
| H3 · Consumo con la tienda cerrada | S/ 8 500 – 15 800 | S/ 0 – 1 500 | Temporizadores en iluminación 23:00–07:00 |
| H4 · Potencia contratada al límite | Riesgo | — | 677 de 686 kW contratados (margen 1,4%) |
| H5 · Precio de energía | Contexto | — | Precio por unidad 3,3 veces mayor; renegociar contrato |
| **Total** | **S/ 77 200 – 115 600 al año** | | **4–7% del gasto anual (S/ 1,74 M)** |

## 3. Por qué hace falta un agente de IA

Un dashboard muestra datos; **el gerente necesita decisiones**. Cada tienda nombra distinto sus
medidores, cada distribuidora tiene otro formato de recibo y cada pregunta del gerente es
diferente. KAREN usa IA en tres puntos, siempre con la cifra calculada por código, nunca por el
modelo:

| Dónde | Qué hace la IA | Control |
|---|---|---|
| **Chat (agente)** | Planifica y encadena 7 herramientas: resumen, hallazgos, detalle, mapa, perfil 24 h, recibo y **simulador real**. Arma planes por impacto y redacta mensajes al responsable. | Guarda G1: toda cifra de la respuesta debe venir de una herramienta; si no, se regenera. Muestra qué datos consultó. |
| **Lectura de recibos** | Si el PDF no tiene plantilla conocida, extrae los campos (29 de 30 correctos en la prueba). | La persona revisa cada campo antes de usarlo. |
| **Mapa de la tienda** | Clasifica medidores con nombres que ninguna regla reconoce (ej. "FCU-03" → aire acondicionado). | Queda marcado "IA" para que la persona lo confirme. |

Modelo: `openai/gpt-oss-120b` vía Groq (API compatible con OpenAI; se cambia por configuración).

## 4. Cliente, canal y modelo de ingresos

- **Cliente que paga:** la cadena (gerencia de operaciones o de finanzas).
- **Canal:** **Zeia**, que ya instala los medidores en las sedes. KAREN es el módulo que convierte
  sus datos en decisiones: Zeia vende más valor por la misma instalación y KAREN llega a cada sede
  sin un equipo comercial propio.
- **Precio propuesto (supuesto):**
  - Suscripción: **S/ 390 por sede al mes**.
  - Incorporación de la sede: **S/ 600 por única vez** (revisión del mapa y de los recibos).
  - Alternativa para clientes escépticos: 15% del ahorro verificado en el recibo durante el primer
    año.

### Economía por sede (supuesto: sede con S/ 50 000 al mes en energía)

| Concepto | Valor |
|---|---|
| Ahorro para el cliente (4–7% del gasto, como en Salaverry) | S/ 24 000 – 40 000 al año |
| Precio KAREN | S/ 4 680 al año |
| **Retorno para el cliente** | **5 a 8 veces lo que paga** |
| Costo de IA (≈100 preguntas al mes + lecturas) | < S/ 5 al mes (orden de magnitud con tarifas públicas de modelos abiertos; a validar) |
| Infraestructura (servidor compartido) | ≈ S/ 10 al mes por sede |
| **Margen bruto de la suscripción** | **> 90%** |

### Escala: una cadena de 300 sedes (supuesto)

| | |
|---|---|
| Ahorro para la cadena | **S/ 7,2 M – 12 M al año** |
| Ingreso KAREN | S/ 1,4 M al año + S/ 180 000 de incorporación |

## 5. Viabilidad técnica

- **Ya funciona:** prototipo completo en el repositorio, con 35 pruebas de backend y 18 de
  frontend; el contrato de la API está en OpenAPI.
- **Cualquier tienda:** el asistente detecta columnas y unidades del CSV, lee recibos y propone el
  mapa. Al reprocesar Salaverry con el flujo genérico se obtienen las mismas cifras que el análisis
  manual (diferencia 0,00%).
- **Rinde:** un CSV de 754 MB (4,5 millones de filas, 18 medidores) se procesa en ~1 minuto con
  DuckDB en una laptop.
- **Stack:** FastAPI + DuckDB + PyMuPDF (backend), React + Vite (frontend), LLM por API. Se
  despliega en cualquier nube (Render, Railway, AWS) sin GPU.

## 6. Riesgos y cómo se mitigan

| Riesgo | Mitigación |
|---|---|
| El ahorro estimado no se cumple | Rangos con supuestos visibles; el piloto mide el ahorro contra el recibo real. |
| La IA inventa una cifra | Las cifras las calcula el código; la guarda G1 bloquea números sin respaldo. |
| Datos de mala calidad (medidores caídos, unidades mezcladas) | Detección automática de unidades y saltos de contador; avisos en el asistente. |
| Confort del cliente al bajar el aire acondicionado | Reducciones cortas (30 min) con pre-enfriamiento; el simulador permite elegir el %. |
| Clientes con tarifa regulada | Fuera del alcance actual; siguiente versión (plantillas de recibo MT3/MT4). |

## 7. Siguiente paso: piloto de 90 días

1. **Piloto con 10 sedes** de una cadena cliente de Zeia.
2. **Métrica de éxito:** el ahorro en el recibo (antes vs. después) es de al menos el 50% del
   estimado por KAREN, y el gerente usa KAREN cada semana.
3. **Producto:** conexión directa a la API de Zeia (sin subir CSV), alertas por WhatsApp antes de
   la hora punta (18–23 h), vista de 300 sedes ordenada por ahorro, lectura automática del plano
   unifilar.

**Repositorio:** https://github.com/juanATLE/KAREN
