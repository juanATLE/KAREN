# 01 · Datos

## Fuentes

### CSV — `Data Zeia Prueba - 2026-04-01 al 2026-09-30.csv`
Formato largo, 1 fila = (minuto, tablero, punto de medición). Columnas relevantes:

| Columna original | Nombre interno | Nota |
|---|---|---|
| Fecha, Hora | `ts` | zona America/Lima |
| Tablero | `tablero` | ej. `TG-TR2 (TF-AA) - HVAC` |
| Punto de Medicion | `punto` | ej. `Chiller 1` |
| Potencia activa total | `P_kw` | **verificar unidad (kW vs W)** |
| Potencia reactiva total | `Q_kvar` | |
| Consumo energía activa hacia adelante | `Ea` | **contador acumulado** |
| Consumo energía reactiva hacia adelante | `Er` | contador acumulado |
| Voltaje RS/ST/RT | `V_rs…` | ~456 V |
| Corriente R/S/T | `I_r…` | para desbalance |
| THD (6 columnas) | — | 95 % NA → ignorar |

### Recibos (Kallpa, cliente libre, suministro 2624580, BRG Chavarría 220 kV)
Se extraen a `recibos.csv` con una fila por mes: energía HP/HFP (MWh), precio energía (US$/MWh),
potencia coincidente (kW) y su fecha/hora, demanda máx HP/HFP, potencia contratada (686 kW),
peaje principal, peajes secundarios, VAD HP/HFP, reactiva en exceso (kVArh y S/), alumbrado,
FOSE, LER, FISE, totales US$ y S/.

### Unifilar
PDF vectorial → texto + coordenadas → LLM arma JSON → **revisión manual** → `unifilar.json`
(esquema en `contracts/openapi.yaml#/components/schemas/Unifilar`).

## Pipeline (se ejecuta una vez, offline)

```
CSV ──► limpieza ──► energía por minuto ──► agregados 15 min / hora / día / mes ──► parquet
Recibos ──► recibos.csv
Unifilar ──► unifilar.json
                     └──► motor de hallazgos ──► hallazgos.json, recibo_asignado.json
```

## Reglas (obligatorias)

- D1. **Energía por intervalo = diferencia del contador** por punto, ordenado por `ts`.
  Diferencias negativas o > 3× el p99 → NA (reinicio de contador / error).
- D2. Validación cruzada: `kWh_por_minuto ≈ P_kw / 60`. Si no cuadra, revisar unidades.
- D3. **No doble conteo:** solo se suman puntos hoja del árbol del unifilar, o el medidor
  general solo. Nunca general + hijos.
- D4. **Consumo no medido** = general − Σ hijos directos medidos.
- D5. Horas punta (HP) = 18:00–23:00. Resto = HFP.
- D6. Demanda coincidente: usar la fecha/hora exacta que reporta cada recibo.
- D7. Exceso de reactiva facturable = max(0, kVArh − 0,30 × kWh) del mes.
- D8. Tipo de cambio: parámetro `TC` en `config.yaml` (por defecto 3,50). Toda cifra en S/
  que use TC lo declara en `supuestos`.
- D9. Horario de atención de la tienda: parámetro `horario` en `config.yaml`
  (**pendiente confirmar**). Define "consumo con tienda cerrada".

## Validación (criterio A3)
Tabla mes a mes: `kWh_CSV` vs `Energía Activa BRG` del recibo, error %. Se muestra en el
pitch como prueba de confiabilidad.
