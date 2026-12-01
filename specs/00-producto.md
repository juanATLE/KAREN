# 00 · Producto

## Problema
Empresas con muchas sedes pagan recibos sin saber qué equipos o áreas consumen ni por qué.
No conocen su infraestructura eléctrica → ineficiencias de hasta USD 10 000/año por sede.

## Usuario
Gerente general de una cadena (~300 sedes, ~S/ 50 000/mes en energía). Sin formación técnica.
Necesita en 2 minutos: **qué pasa, qué revisar, por qué, cuánto ahorra.**

## Datos disponibles (una tienda: Tiendas Peruanas – Salaverry)
- Unifilar (.dwg → PDF/DXF)
- CSV 01/04–30/09/2026, 1 registro/minuto, ~17 puntos de medición (4,5 M filas)
- 6 recibos Kallpa (cliente libre), abr–set 2026

## Propuesta de valor (una frase)
"Te decimos qué equipo de tu tienda causa cada sol de tu recibo, y qué hacer mañana para pagar menos."

## Alcance (DEBE)
- R1. Pantalla resumen con ahorro anual estimado (rango en S/).
- R2. 3–5 hallazgos con: ahorro S/, acción concreta, responsable, evidencia gráfica.
- R3. Unifilar interactivo coloreado por estado (rojo/amarillo/verde).
- R4. "Tu recibo explicado": cada cargo del recibo asignado a tableros.
- R5. Chat que responde con datos reales (herramientas), nunca inventa cifras.
- R6. Todo en lenguaje no técnico (ver reglas en 04-frontend.md).

## Fuera de alcance
- Conexión a medidores en tiempo real.
- Login, multiusuario, base de datos.
- Más de una tienda real (la vista de 300 sedes es solo concepto en el pitch).

## Criterios de aceptación globales
- A1. Un gerente entiende el hallazgo principal en < 30 s sin preguntar nada.
- A2. Toda cifra en pantalla o en el chat sale del backend, no del LLM.
- A3. La energía mensual del CSV coincide con el recibo con error < 5 %.
- A4. La demo completa corre en < 3 min y funciona sin internet (respuestas de chat de respaldo).

## Criterios del jurado → cómo los cubrimos
| Criterio | Cobertura |
|---|---|
| Claridad para no técnicos | soles, analogías, 1 acción por hallazgo, semáforo |
| Uso efectivo de patrones | cruce unifilar + CSV + recibo, validación contra recibo |
| Simplicidad / utilidad | 3 vistas, sin configuración |
