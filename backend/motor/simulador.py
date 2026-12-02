"""Simulador "¿y si...?" (POST /api/simular) con los datos reales de cada tienda.

No inventa un modelo nuevo: parte del ahorro que ya calculó cada hallazgo
(hallazgos.json, salido del pipeline o del motor) y lo escala según cuánto de
la acción se aplica. Cada hallazgo se calculó con un escenario base explícito:

- H1 pico de 7 pm: 25% menos de aire acondicionado (y 10% de iluminación) en el pico.
- H2 reactiva: eliminar el cargo con un banco de condensadores que funcione bien.
- H3 tienda cerrada: evitar el 70% del consumo nocturno de iluminación (30% queda como base).

Como el cargo por potencia y la energía son lineales en kW/kWh, el ahorro de
una acción parcial es proporcional: ahorro(x) = ahorro_base * x / x_base.
"""

ESCENARIOS = {
    # accion: (id del hallazgo, parametro, valor base, mínimo, máximo, unidad legible)
    "reducir_pico_19h": ("H1", "reduccion_pct", 25.0, 5.0, 50.0),
    "apagar_noche": ("H3", "apagado_pct", 70.0, 10.0, 90.0),
    "instalar_condensadores": ("H2", "eficacia_pct", 100.0, 50.0, 100.0),
}


class NoAplica(Exception):
    """La tienda no tiene el hallazgo que la acción necesita (p. ej. sin cargo por reactiva)."""


def _soles(n: float) -> str:
    return f"S/ {n:,.0f}"


def simular(accion: str, parametros: dict | None, hallazgos: list[dict]) -> dict:
    if accion not in ESCENARIOS:
        raise ValueError(f"Acción desconocida: {accion}")
    hid, clave, base, minimo, maximo = ESCENARIOS[accion]
    h = next((x for x in hallazgos if x["id"] == hid), None)
    if not h or not h.get("ahorro_anual_soles"):
        raise NoAplica(f"Esta tienda no tiene datos para simular «{accion}» (falta el hallazgo {hid}).")

    p = dict(parametros or {})
    try:
        valor = float(p.get(clave, base))
    except (TypeError, ValueError):
        valor = base
    valor = max(minimo, min(maximo, valor))

    central = (h["ahorro_anual_soles"]["min"] + h["ahorro_anual_soles"]["max"]) / 2
    anual = round(central * valor / base, -2)
    mensual = round(anual / 12, -1)
    inv = h.get("inversion_soles") or {}
    inversion = inv.get("max")
    retorno = round(inversion / mensual, 1) if inversion and mensual else None

    if accion == "reducir_pico_19h":
        texto = (f"Si bajas {valor:.0f}% la carga del aire acondicionado entre 6:45 y 7:15 pm, "
                 f"pagarías unos {_soles(mensual)} menos al mes ({_soles(anual)} al año).")
    elif accion == "apagar_noche":
        texto = (f"Si apagas el {valor:.0f}% de la iluminación que queda prendida con la tienda cerrada, "
                 f"ahorras unos {_soles(mensual)} al mes ({_soles(anual)} al año).")
    else:
        texto = (f"Con un banco de condensadores que corrija el {valor:.0f}% del problema, dejas de pagar "
                 f"unos {_soles(mensual)} al mes ({_soles(anual)} al año).")
    if retorno is not None:
        texto += f" Con una inversión de hasta {_soles(inversion)}, se paga en {retorno:g} meses."

    return {
        "mock": False,
        "ahorro_mensual_soles": mensual,
        "ahorro_anual_soles": anual,
        "explicacion": texto,
        "supuestos": [
            f"Parte del hallazgo {hid} ({h['titulo']}), calculado con datos reales de la tienda",
            f"Escenario base del hallazgo: {clave.replace('_pct', '')} {base:.0f}%; "
            f"se escaló a {valor:.0f}% (rango permitido {minimo:.0f}–{maximo:.0f}%)",
            "Ahorro proporcional: el cargo por potencia y la energía son lineales en kW y kWh",
        ],
        "parametros_usados": {clave: valor},
    }
