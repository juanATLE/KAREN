# 07 · Multitienda: incorporar cualquier tienda

Hasta ahora todo el análisis se armó a mano para Salaverry (pipeline/01–08).
Este spec convierte ese pipeline en un **motor reutilizable**: cualquier tienda
sube sus recibos y su CSV de medidores, confirma lo que KAREN entendió, y
obtiene el mismo resumen, mapa, recibo y chat.

## Principios

1. **La persona confirma, KAREN propone.** Nada extraído automáticamente
   (recibos, unidades, mapa) se usa sin una pantalla de revisión.
2. **Reglas por categoría, no por nombre de tablero.** Los hallazgos usan
   `categoria` (climatizacion, iluminacion, …), nunca ids como "TG-TR2".
3. **Mismo contrato de salida.** Una tienda nueva produce exactamente los
   mismos JSON (Resumen, Hallazgos, Unifilar, Perfil, Recibos) que Salaverry,
   así el frontend y el chat no cambian.
4. **Salaverry sigue funcionando igual.** Es la tienda `salaverry`, servida
   desde `data/` como hasta ahora. Las nuevas viven en `data/tiendas/<id>/`.

## Flujo (frontend: asistente "Nueva tienda")

| Paso | Pantalla | Qué hace el backend |
|---|---|---|
| 1. Datos | Nombre, horario de atención, proveedor, tipo de cliente (libre/regulado), tipo de cambio | `POST /api/tiendas` crea `data/tiendas/<id>/config.json` |
| 2. Recibos | Arrastrar PDFs → tarjeta editable por mes con avisos; se puede quitar un recibo o todos | `POST /api/tiendas/{id}/recibos` extrae; `PUT` guarda lo confirmado (lo que no viene en la lista se borra, PDF incluido) |
| 3. Consumo | Subir CSV → ver medidores detectados, unidad (kW/MW) y rango de fechas | `POST /api/tiendas/{id}/consumo` → parquet + vista previa |
| 4. Mapa | Árbol propuesto: nombre simple, categoría, de quién depende, incluir/excluir | `GET /api/tiendas/{id}/mapa` propone; `PUT` guarda |
| 5. Procesar | Barra de progreso → abre la tienda | `POST /api/tiendas/{id}/procesar`; `GET .../estado` |

El asistente retoma donde quedó (el estado vive en el servidor). Cada paso
muestra qué falta antes de habilitar "Siguiente".

## Paso 2 · Recibos

Extracción en dos niveles, en este orden:

1. **Plantillas conocidas** (hoy: Kallpa, el parser de `pipeline/01_recibos.py`
   movido a `backend/motor/plantillas/kallpa.py`). Exacto y sin costo.
2. **IA** si ninguna plantilla reconoce el PDF: se extrae el texto con
   PyMuPDF y el LLM (mismo proveedor que el chat) devuelve los campos en JSON.
   Si no hay `LLM_API_KEY`, el recibo queda con campos vacíos para llenar a mano.

Campos normalizados (`ReciboExtraido.campos`). Los marcados * son obligatorios
para procesar:

| Campo | Uso |
|---|---|
| `mes`* (AAAA-MM) | eje de todo |
| `total_soles`* | resumen, recibo |
| `energia_total_mwh`* | recibo, H5 |
| `precio_energia_usd_mwh` | H5, recibo (si viene en soles se convierte con el TC) |
| `demanda_max_hfp_kw` | H4 |
| `potencia_contratada_hfp_kw` | H4 |
| `demanda_coincidente_kw`, `demanda_coincidente_fecha` | H1 (momento del pico) |
| `costo_potencia_soles_kw` | H1 (S/ por kW-mes en hora punta, con peajes) |
| `reactiva_exceso_soles` | H2 |

Validaciones (avisos, no bloquean salvo obligatorios faltantes): mes repetido,
valores negativos, demanda > 1.5× contratada, precio implícito fuera de
10–400 US$/MWh, total fuera de 0.3×–3× la mediana de los otros meses.

## Paso 3 · Consumo

Formato esperado: un CSV largo (una fila por minuto y medidor). Columnas
reconocidas por sinónimos (sin tildes ni mayúsculas): fecha, hora (o
fecha_hora), tablero, punto de medición, potencia activa, energía activa
(contador) y, opcional, energía reactiva (contador). Si falta una obligatoria
se informa cuál.

**Detección de unidades por medidor:** se compara la potencia promedio con la
tasa del contador de energía (kWh/min × 60). Si la razón es ~1000 la potencia
viene en MW; si es ~1, en kW. (Así se resolvió a mano en Salaverry.) El
factor queda visible y editable en el paso 4.

## Paso 4 · Mapa

Propuesta automática a partir de la jerarquía del CSV:

- Raíz virtual "Entrada de energía" (sin medidor).
- Por cada `tablero` del CSV: si un punto se llama "general"/"llave
  general"/igual al tablero, es el padre del resto de su grupo; si no, se crea
  un agrupador virtual sin medidor.
- Categoría sugerida por palabras clave del nombre (alumbrado→iluminacion,
  chiller/hvac/uma/aa→climatizacion, bomba/bah→agua, emergencia/tge→emergencia,
  vm/ventil→ventilacion; si no, `null`).

La persona puede: renombrar (nombre simple), cambiar categoría, cambiar el
padre, **excluir** un medidor (p. ej. una medición duplicada como TTA-TR1 en
Salaverry) y agregar agrupadores sin medidor (p. ej. "Transformador 1").

Lectura automática del PDF del diagrama unifilar: **fuera de alcance** de esta
versión (siguiente paso). El diagrama puede subirse como referencia visual.

## Paso 5 · Procesar (motor)

`backend/motor/` reemplaza los pasos 03–08 del pipeline, parametrizado por tienda:

1. Agregados mensual y horario (con el factor de unidad de cada medidor).
2. Hallazgos genéricos:
   - **H1 pico**: por categoría, suma la potencia de los *nodos medidos de
     nivel más alto* de cada rama (evita doble conteo) en ±15 min alrededor de
     `demanda_coincidente_fecha`. Reducción factible: 25 % climatización,
     10 % iluminación. Requiere fecha de pico y `costo_potencia_soles_kw`.
   - **H2 reactiva**: `reactiva_exceso_soles` del recibo, anualizado; reparto
     por categoría con Ea/Er del CSV si hay contador reactivo.
   - **H3 tienda cerrada**: consumo fuera del horario de atención (config)
     en iluminación, línea base 30 %.
   - **H4 potencia contratada**: demanda máxima vs contratada.
   - **H5 precio**: variación del precio de energía vs variación del consumo.
   Un hallazgo cuyos datos faltan **no se genera** (y se anota en
   `estado.avisos`), en vez de inventar.
3. Resumen, Unifilar (con `nivel`, `categoria`, `en_revision`, estados desde
   los hallazgos), Perfiles por nodo, Recibos.

Validación del motor: procesar los archivos de Salaverry con el mapa
equivalente al manual debe reproducir los hallazgos del pipeline original
(mismos montos ±1 %).

## API

Todos los GET existentes aceptan `?tienda=<id>` (por defecto `salaverry`).
`POST /api/chat` acepta `tienda` en el cuerpo. Endpoints nuevos y esquemas en
`contracts/openapi.yaml` (sección *Tiendas*).

## Fuera de alcance (siguiente versión)

- Lectura automática del diagrama unifilar (PDF/DWG).
- Usuarios, contraseñas y permisos por tienda.
- Tarifas reguladas (MT2/MT3/MT4) con su estructura de cargos propia.
- Base de datos (hoy: archivos por tienda en `data/tiendas/`).
