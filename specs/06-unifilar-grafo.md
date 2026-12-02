# 06 · Vista "Tu tienda": grafo de infraestructura energética

## Objetivo
Que un gerente sin formación técnica entienda en 10 segundos **cómo está armada su tienda
y por dónde se le va la plata**, y sepa qué punto tocar primero.
Es un híbrido **árbol + Sankey**: la estructura eléctrica (quién alimenta a quién) y el flujo
de soles (grosor de las conexiones) en una sola imagen. **Estática**: nada se mueve.

## Principios de diseño (no negociables)
1. **Cada atributo visual significa algo.** Nada decorativo.
2. **Soles siempre visibles** en cada nodo. Nunca kWh salvo en el panel de detalle.
3. **El semáforo es independiente del color de categoría.** Color = qué es; aura = cómo está.
4. **Sin movimiento.** Solo cambios de opacidad (≤150 ms) al pasar el mouse o seleccionar.
   Ni zoom animado, ni física, ni partículas.
5. **Lenguaje del gerente** (ver tabla en 04-frontend.md). Nombre técnico solo como subtítulo.

## Lenguaje visual

### Forma = tipo de nodo (columna)
| Nivel | Tipo (`tipo`) | Forma | Tamaño |
|---|---|---|---|
| 0 | `acometida` | Rombo | fijo 32 px |
| 1 | `transformador` | Hexágono con texto corto dentro (`TR-1`) | fijo 40 px |
| 2 | `tablero_general` | Cuadrado redondeado (rx 8) | alto ∝ √soles, 28–56 px |
| 3 | `tablero` / `carga` | Círculo | radio = 6 + 2.2·√(soles/1000), máx 30 px |
| — | `no_medido` (virtual) | Círculo con borde punteado y relleno al 60 % | igual que nivel 3 |

Rombo y hexágono: relleno `#5F5E5A`, texto interno `#F1EFE8`. Son infraestructura, no consumo.

### Color = categoría (`categoria`)
| Categoría | Relleno | Borde / conexión | Nombre para el gerente |
|---|---|---|---|
| `climatizacion` | `#5DCAA5` | `#0F6E56` | Aire acondicionado |
| `iluminacion` | `#AFA9EC` | `#534AB7` | Iluminación |
| `tomacorrientes` | `#ED93B1` | `#993556` | Enchufes y equipos |
| `agua` | `#85B7EB` | `#185FA5` | Agua y bombas |
| `emergencia` | `#F0997B` | `#993C1D` | Respaldo y emergencia |
| `ventilacion` | `#97C459` | `#3B6D11` | Ventilación |
| `no_medido` | `#D3D1C7` | `#888780` | Sin medidor |

Tableros generales usan el color de su categoría dominante (la de mayor gasto entre sus hijos).

### Aura = estado (`estado`)
| Estado | Dibujo | Significado |
|---|---|---|
| `rojo` | Anillo `#E24B4A` 2.5 px a r+5 + distintivo círculo rojo con "!" | Ahorro alto |
| `amarillo` | Anillo `#EF9F27` 2 px a r+5 + distintivo ámbar con "!" (texto `#412402`) | Revisar |
| `verde` | Solo distintivo pequeño verde `#97C459` con check `#173404` | Normal |
| `gris` | Distintivo gris `#888780` con "?" | Sin datos |
| `en_revision` (flag aparte) | Ícono pequeño de advertencia junto a la etiqueta | Datos inconsistentes |

Distintivo: arriba a la derecha del nodo (ángulo −45°).

### Conexiones = flujo de soles
- Curva Bézier cúbica horizontal del borde derecho del padre al borde izquierdo del hijo.
- **Grosor = soles del hijo / soles del nodo más grande × 28 px**, mínimo 2 px.
- **Apiladas en el origen (estilo Sankey):** en el borde del padre, las conexiones salientes se
  apilan verticalmente en el orden de sus hijos, sin superponerse.
- Color: borde de la categoría del hijo, opacidad 0.35. Nivel 0→1: gris `#888780` a 0.28.
- Conexiones hacia `no_medido`: punteadas.

### Etiquetas
- Nivel 3: a la derecha del círculo. Línea 1: `nombre_simple` (12 px, 500). Línea 2:
  `S/ 21,7 mil/mes` (11 px, secundario).
- Niveles 0–2: debajo de la forma, centradas, mismas dos líneas.
- Formato de soles: `S/ 21,7 mil`, coma decimal, sin decimales si ≥ 100 mil.

### Encabezado (fuera del SVG)
"Tu tienda gasta **S/ 145 mil al mes**. **3 puntos** necesitan atención."
El número de puntos = nodos con estado `rojo` o `amarillo`.

### Leyenda (debajo, fuera del SVG)
Forma (rombo = red, hexágono = transformador, cuadrado = tablero principal, círculo = área),
"tamaño y grosor = soles", y los 4 distintivos de estado.

## Layout
- **Columnas por nivel** (izquierda → derecha), siempre horizontal, también en móvil.
  x de columna: 0 → 8 %, 1 → 30 %, 2 → 52 %, 3 → 72 % del ancho; etiquetas del nivel 3 usan el resto.
- **y de las hojas:** repartidas en orden, agrupadas por padre, alto de fila 56 px, separación
  extra de 20 px entre grupos. Orden dentro de cada grupo: soles descendente.
- **y de cada padre = promedio de la y de sus hijos** (árbol ordenado). Nodos sin hijos medidos
  se colocan en la siguiente fila libre.
- El SVG usa `viewBox` con ancho fijo 760 y alto = filas × 56 + márgenes; `width: 100%`.
  En pantallas < 640 px se ocultan los subtítulos técnicos y se conserva todo lo demás.
- **Regla de consistencia:** si la suma de soles de los hijos > soles del padre (pinzas mal
  calibradas), escalar los hijos proporcionalmente para dibujar y marcar `en_revision`.
- **Nodo virtual "No medido":** si `total_recibo − Σ medidores generales > 5 %`, agregar un
  nodo `no_medido` colgando de la acometida con la diferencia.

## Interacción
- **Hover sobre nodo o conexión:** se resalta su camino hasta la raíz (opacidad 1) y el resto
  baja a 0.3. Tooltip con nombre técnico y % del gasto total.
- **Click en nodo:** abre panel de detalle (lateral en escritorio ≥ 1024 px, hoja inferior en
  móvil) con:
  1. `nombre_simple`, nombre técnico, S/ al mes y % del total.
  2. Estado en una frase.
  3. Hallazgos asociados (`GET /api/hallazgos`, filtrados por `tableros` que incluyan el id),
     cada uno con ahorro y acción.
  4. Perfil 24 h (`GET /api/tableros/{id}/perfil`) como gráfico de línea pequeño con la franja
     18–23 h sombreada.
- **Click en el fondo o `Esc`:** cierra el panel y quita el resaltado.
- **Teclado:** cada nodo es focusable (`tabindex=0`, `role="button"`, `aria-label` con nombre,
  soles y estado). `Enter` abre el panel.
- **Accesibilidad:** `<svg role="img">` con `<title>` y `<desc>`; el estado nunca depende solo
  del color (siempre hay distintivo con símbolo).

## Tratamiento visual ("estilo Spore")
Inspirado en el editor de criaturas/ecosistema de Spore: formas glossy tipo "orbe orgánico",
no planas. Esto es tratamiento de superficie, nunca cambia el significado de un color ni
rompe los no-negociables de arriba (nada se mueve, los hex semánticos de categoría/estado
se mantienen exactos).
- Cada forma (círculo, cuadrado redondeado, hexágono, rombo) se rellena con un
  `radialGradient` propio: centro un poco más claro (mezcla hacia blanco ~25%) que el hex de
  categoría, borde el hex exacto de la tabla. Da el efecto "esfera con luz".
  No se usa en el relleno punteado de `no_medido` (se mantiene plano, es "sin datos").
- Las auras de estado (`rojo`/`amarillo`) llevan un `feGaussianBlur` suave (glow) detrás del
  anillo, además del anillo nítido — como una membrana que "respira" (sin animar: el blur es
  estático, solo una capa extra).
- Sombra suave (`feDropShadow`, 2-3 px, opacidad baja) debajo de cada forma de nivel 2-3 para
  dar sensación de profundidad/volumen, consistente con que son "células" del organismo tienda.
- Conexiones con extremos redondeados (`stroke-linecap: round`) en vez de rectos.
- Esto es tratamiento de software (SVG filters/gradients), no asset artístico: cero
  dependencias nuevas, cero animación, cero impacto en los criterios de aceptación de abajo.

## Datos (cambios al contrato)
`Unifilar.nodos[]` debe incluir, además de lo existente:
- `nivel` (0–3), `categoria` (enum de la tabla), `consumo_mes_soles` (número),
  `consumo_mes_kwh` (número), `pct_total` (número), `en_revision` (boolean).
- `Unifilar` agrega `total_mes_soles` y `n_alertas`.
**Flujo SDD:** primero actualizar `contracts/openapi.yaml` + `mocks/unifilar.json`, correr
`pytest -q` en `backend/`, y recién después el frontend.

### Datos de la tienda para el mock (reales; S/ calculados con el costo promedio de los
recibos, S/ 0,635/kWh con TC 3,50; promedio mensual abr–set 2026)
| id | nombre_simple | nivel | padre | categoria | S/ mes | estado | en_revision |
|---|---|---|---|---|---|---|---|
| RED | Red eléctrica | 0 | — | — | 145 000 | gris | no |
| TR-1 | Transformador tienda | 1 | RED | — | 61 000 | verde | no |
| TR-2 | Transformador aire acond. | 1 | RED | — | 58 600 | rojo | no |
| TG-TR1 | Tablero principal tienda | 2 | TR-1 | iluminacion | 41 300 | verde | no |
| TGE-TR1 | Tablero de emergencia | 2 | TR-1 | emergencia | 19 700 | verde | no |
| TG-TR2 | Tablero aire acondicionado | 2 | TR-2 | climatizacion | 58 600 | rojo | no |
| TD-A1 | Luces 1.er piso | 3 | TG-TR1 | iluminacion | 15 900 | verde | sí |
| TD-A2 | Luces 2.º piso | 3 | TG-TR1 | iluminacion | 14 800 | amarillo | sí |
| TD-A3 | Luces 3.er piso | 3 | TG-TR1 | iluminacion | 12 300 | verde | sí |
| TD-A4 | Luces 4.º piso | 3 | TG-TR1 | iluminacion | 12 100 | verde | sí |
| TD-FE | Equipos de emergencia | 3 | TGE-TR1 | emergencia | 5 100 | gris | sí |
| CH1 | Enfriador 1 | 3 | TG-TR2 | climatizacion | 21 700 | rojo | no |
| CH2 | Enfriador 2 | 3 | TG-TR2 | climatizacion | 18 100 | rojo | no |
| BAHS | Bombas agua fría 2 | 3 | TG-TR2 | agua | 4 400 | verde | no |
| UMAS1 | Ventiladores de aire 1 | 3 | TG-TR2 | ventilacion | 4 000 | amarillo | no |
| UMAS2 | Ventiladores de aire 2 | 3 | TG-TR2 | ventilacion | 3 400 | amarillo | no |
| SUBTD | Subtablero aire | 3 | TG-TR2 | climatizacion | 3 400 | verde | no |
| BAHP | Bombas agua fría 1 | 3 | TG-TR2 | agua | 2 200 | verde | no |
| VM | Ventilación mecánica | 3 | TG-TR2 | ventilacion | 700 | amarillo | no |
| NO-MED | Sin medidor | 3 | RED | no_medido | 25 400 | gris | no |

Notas: TR-1 = TG-TR1 + TGE-TR1. Las 4 pinzas de iluminación suman más que su tablero
principal → `en_revision` y se escalan al dibujar. "Red normal" de TTA-TR1 es duplicado del
TGE-TR1 y no se dibuja.

## Componentes (frontend/src/components/infra/)
- `InfraGraph.tsx`: calcula layout y dibuja el SVG. Recibe `Unifilar`.
- `layout.ts`: función pura `calcularLayout(nodos) → {nodos posicionados, enlaces}`. Con tests.
- `shapes/` → `Rombo`, `Hexagono`, `CuadroTablero`, `CirculoArea` (props: x, y, tamaño, colores).
- `EstadoBadge.tsx`, `Enlace.tsx`, `Leyenda.tsx`, `PanelDetalle.tsx`.
- `formato.ts`: `formatoSoles(n)`.
- Sin librerías de grafos. SVG + React puro. Recharts solo para el perfil 24 h del panel.

## Criterios de aceptación
- [ ] Con el mock real, se ven los 20 nodos sin superposición de formas ni etiquetas.
- [ ] El grosor de cada conexión es proporcional a sus soles (verificable en `layout.ts` tests).
- [ ] Las conexiones salientes de un padre no se cruzan entre sí en el origen.
- [ ] Los nodos con `estado` rojo/amarillo tienen aura + distintivo; ninguno depende solo del color.
- [ ] Hover resalta el camino a la raíz; click abre el panel con hallazgos y perfil 24 h.
- [ ] Funciona en 375 px de ancho (móvil) y 1440 px (escritorio) sin scroll horizontal.
- [ ] Modo oscuro: texto legible (etiquetas usan variables CSS, no colores fijos).
- [ ] Nada se desplaza ni anima; solo opacidad.
