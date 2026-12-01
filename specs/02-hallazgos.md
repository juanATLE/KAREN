# 02 · Hallazgos

Cada hallazgo es una función pura: `datos → Hallazgo` (esquema en el contrato).
Todos devuelven `ahorro_anual_soles` como **rango** y una lista de `supuestos`.

| ID | Nombre para el gerente | Prioridad |
|---|---|---|
| H1 | Lo que pagas por el pico de las 7 pm | DEBE |
| H2 | Cargo por mal uso de energía (reactiva) | DEBE |
| H3 | Consumo con la tienda cerrada | DEBE |
| H4 | Estás al límite de tu potencia contratada | DEBE |
| H5 | El precio de tu energía se triplicó | DEBE (contexto) |
| H6 | El aire acondicionado no baja en invierno | PUEDE |
| H7 | Consumo que nadie está midiendo | PUEDE |
| H8 | Transformador encendido casi vacío de noche | PUEDE |

---

## H1 · Pico coincidente (≈ 18:45–19:15)
- **Entrada:** recibos (kW coincidente, fecha/hora, precio potencia US$/kW, peaje principal S/./kW,
  VAD HP S/./kW), CSV potencia por tablero en esa ventana.
- **Cálculo:** costo por kW-mes = precio_potencia × TC + peaje_principal + VAD_HP.
  Para cada tablero: kW promedio en la ventana de 30 min alrededor de la hora coincidente.
  Reducción factible = parámetro por tipo de carga (HVAC 20–30 %, iluminación 10 %, resto 0).
- **Salida:** ahorro = Σ reducción_kW × costo_kW × 12.
- **Acción:** "Programar los chillers para pre-enfriar antes de las 6 pm y bajar su carga entre 6:45 y 7:15 pm."
- **Aceptación:** el top de tableros en la ventana suma ≥ 80 % de la demanda coincidente.

## H2 · Reactiva
- **Entrada:** CSV `Er`, `Ea` por tablero; recibos (kVArh en exceso, S/).
- **Cálculo:** FP por tablero = cos(atan(kVArh/kWh)). Asignar el exceso facturado en proporción
  a la reactiva de cada tablero con FP < 0,96.
- **Salida:** ahorro = Σ S/ reactiva de los 6 meses × 2 (anualizado). Inversión: banco de
  condensadores (rango de referencia, marcar como supuesto).
- **Acción:** "Instalar/revisar banco de condensadores en el tablero X."
- **Aceptación:** la suma asignada = total facturado ± 1 %.

## H3 · Tienda cerrada
- **Entrada:** CSV + `horario`.
- **Cálculo:** kWh fuera de horario / kWh total, por tablero. Línea base nocturna = p10 de las
  noches. Exceso = kWh nocturno − línea base razonable (parámetro por tipo de carga).
- **Salida:** ahorro = exceso_kWh × precio_energía_promedio (US$/MWh × TC / 1000) × 12/6.
- **Acción:** "Apagar X entre 23:00 y 07:00 (temporizador)."
- **Aceptación:** gráfico de perfil 24 h donde se ve el consumo nocturno.

## H4 · Potencia contratada
- **Entrada:** recibos (demanda máx HFP vs 686 kW), CSV potencia total.
- **Cálculo:** margen % = 1 − demanda_max / contratada; días con > 95 %.
- **Salida:** riesgo (no ahorro): severidad alta si margen < 3 %.
- **Acción:** "Revisar el contrato o limitar arranques simultáneos al mediodía."

## H5 · Precio de la energía
- **Entrada:** recibos (US$/MWh por mes, MWh).
- **Cálculo:** variación de precio y de consumo abr → set.
- **Salida:** tipo `contexto` (sin ahorro). Mensaje: "Consumiste 6 % menos y pagaste 3,4×
  más por energía."
- **Acción:** "Revisar la fórmula de precio del contrato con Kallpa." (puente a Nomyra en el pitch)

## H6–H8
Especificar solo si H1–H5 están terminados.

## Reglas comunes
- Texto `explicacion_simple`: máximo 2 frases, sin siglas, con una analogía si ayuda.
- `confianza`: alta (dato directo de recibo), media (cruce CSV + recibo), baja (depende de supuestos).
- Ningún hallazgo se muestra sin `evidencia`.
