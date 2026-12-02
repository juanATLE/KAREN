# -*- coding: utf-8 -*-
"""Plantilla de recibo Kallpa (cliente libre). Antes vivia en
pipeline/01_recibos.py; ahora la usan tanto ese script como el motor.

Reconstruye las filas de la tabla agrupando palabras por banda vertical y
busca cada concepto por secuencia exacta de tokens.
"""
import re
from pathlib import Path

import fitz

MESES = {
    "Enero": "01", "Febrero": "02", "Marzo": "03", "Abril": "04", "Mayo": "05", "Junio": "06",
    "Julio": "07", "Agosto": "08", "Setiembre": "09", "Septiembre": "09", "Octubre": "10",
    "Noviembre": "11", "Diciembre": "12",
}

NUM_RE = re.compile(r"^-?[\d,]+\.?\d*$")
FECHA_RE = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$")


def num(s):
    return float(s.replace(",", "").replace("%", ""))


def rows_from_pdf(path):
    """Agrupa las palabras del PDF en filas de tabla por cercania vertical
    (y), ordenadas por x -> reconstruye 'Concepto cantidad unidad precio
    unidad importe' como una sola fila legible."""
    doc = fitz.open(str(path))
    page = doc[0]
    words = sorted(page.get_text("words"), key=lambda w: w[1])
    bands = []
    TOL = 1.2
    for w in words:
        if bands and abs(w[1] - bands[-1][0]) <= TOL:
            bands[-1][1].append(w)
            bands[-1][0] = (bands[-1][0] * (len(bands[-1][1]) - 1) + w[1]) / len(bands[-1][1])
        else:
            bands.append([w[1], [w]])
    out = []
    for y, ws in bands:
        ws = sorted(ws, key=lambda w: w[0])
        out.append([w[4] for w in ws])
    return out


def nums_in(tokens):
    return [t for t in tokens if NUM_RE.match(t)]


def find_row(rows, *label_tokens):
    """Fila cuyos tokens contienen la secuencia exacta `label_tokens` (match
    por palabra completa, no substring -> evita que "HP" calce dentro de "HP:")."""
    needle = list(label_tokens)
    n = len(needle)
    for row in rows:
        for i in range(len(row) - n + 1):
            if row[i:i + n] == needle:
                return row
    return None


def reconoce(texto: str) -> bool:
    return "kallpa" in texto.lower() and "Sub Total Energía" in texto


def extract_one(path: Path, tc: float) -> dict:
    rows = rows_from_pdf(path)

    mes_row = find_row(rows, "Mes:")
    _, nombre_mes, anio = mes_row[:3]
    mes = f"{anio}-{MESES[nombre_mes]}"

    def demanda(label_tokens):
        row = find_row(rows, *label_tokens)
        valores = nums_in(row)
        fecha = next((t for t in row if FECHA_RE.match(t)), None)
        hora = row[row.index(fecha) + 1] if fecha else None
        return float(valores[0]), f"{fecha} {hora}" if fecha else None

    dem_hp_kw, dem_hp_fecha = demanda(["Demanda", "Máxima", "en", "HP"])
    dem_hfp_kw, dem_hfp_fecha = demanda(["Demanda", "Máxima", "en", "HFP"])
    dem_coinc_kw, dem_coinc_fecha = demanda(["Demanda", "Mensual", "Coincidente"])

    pot_contr_hp = num(find_row(rows, "Potencia", "Contratada", "en", "HP:")[4])
    pot_contr_hfp = num(find_row(rows, "Potencia", "Contratada", "en", "HFP:")[4])

    energia_brg = num(find_row(rows, "Energía", "Activa", "-", "BRG")[-1])
    factor_carga = num(find_row(rows, "Factor", "de", "carga")[-1])

    hp = find_row(rows, "Horas", "Punta", "(HP)")
    hfp = find_row(rows, "Horas", "Fuera", "de", "Punta", "(HFP)")
    sub_energia = find_row(rows, "Sub", "Total", "Energía")
    energia_hp_mwh, _, importe_hp_usd = (num(x) for x in nums_in(hp))
    energia_hfp_mwh, _, importe_hfp_usd = (num(x) for x in nums_in(hfp))
    energia_total_mwh, precio_energia_usd_mwh, importe_energia_usd = (
        num(x) for x in nums_in(sub_energia))

    pot_hp_row = find_row(rows, "Potencia", "HP")
    _, precio_potencia_usd_kw, importe_potencia_usd = (num(x) for x in nums_in(pot_hp_row))

    peaje_principal_row = find_row(rows, "Peaje", "Principal")
    _, precio_peaje_principal, peaje_principal_soles = (num(x) for x in nums_in(peaje_principal_row))

    peajes_secundarios = 0.0
    for label in ["(AD15-MT)", "(AD6-MT)", "(CPSEE)"]:
        row = find_row(rows, "Peaje", "Secundario", label)
        vals = nums_in(row) if row else []
        if vals:
            peajes_secundarios += num(vals[-1])

    cargo_fijo = num(nums_in(find_row(rows, "Cargo", "Fijo"))[-1])
    cargo_mantenimiento = num(nums_in(find_row(rows, "Cargo", "por", "Mantenimiento"))[-1])
    alumbrado_soles = num(nums_in(find_row(rows, "Alumbrado", "Público"))[-1])

    vad_hp_row = find_row(rows, "VAD", "-", "Horas", "Punta")
    vad_hfp_row = find_row(rows, "VAD", "-", "Horas", "Fuera", "de", "Punta")
    _, vad_hp_precio_kw, vad_hp_soles = (num(x) for x in nums_in(vad_hp_row))
    _, vad_hfp_precio_kw, vad_hfp_soles = (num(x) for x in nums_in(vad_hfp_row))

    reactiva_ind = find_row(rows, "Exceso", "de", "Energía", "Reactiva", "Inductiva")
    reactiva_exceso_kvarh, _, reactiva_exceso_soles = (num(x) for x in nums_in(reactiva_ind))

    otros_row = find_row(rows, "Otros")
    otros_soles = num(nums_in(otros_row)[-1]) if otros_row else 0.0

    subtotal_peajes = num(find_row(rows, "Sub", "Total", "Peajes")[-1])
    # "Total S/." aparece 2 veces (peajes y FOSE, en ese orden en el documento)
    total_rows = [r for r in rows if "Total" in r and "S/." in r]
    total_peajes_soles = num(nums_in(total_rows[0])[-1])
    fose_total_con_igv = num(nums_in(total_rows[1])[-1])

    fose_soles = num(nums_in(find_row(rows, "FOSE"))[-1])  # sub total antes de IGV
    ler_soles = num(nums_in(find_row(rows, "LER"))[-1])
    fise_soles = num(nums_in(find_row(rows, "FISE"))[-1])

    resumen_usd = find_row(rows, "Total", "a", "pagar", "US$")
    resumen_sol = find_row(rows, "Total", "a", "pagar", "S/")
    total_usd_final = num(nums_in(resumen_usd)[-1])
    total_soles_parte = num(nums_in(resumen_sol)[-1])

    return {
        "mes": mes,
        "energia_hp_mwh": energia_hp_mwh,
        "energia_hfp_mwh": energia_hfp_mwh,
        "energia_total_mwh": energia_total_mwh,
        "precio_energia_usd_mwh": precio_energia_usd_mwh,
        "demanda_coincidente_kw": dem_coinc_kw,
        "demanda_coincidente_fecha": dem_coinc_fecha,
        "demanda_max_hp_kw": dem_hp_kw,
        "demanda_max_hp_fecha": dem_hp_fecha,
        "demanda_max_hfp_kw": dem_hfp_kw,
        "demanda_max_hfp_fecha": dem_hfp_fecha,
        "potencia_contratada_hp_kw": pot_contr_hp,
        "potencia_contratada_hfp_kw": pot_contr_hfp,
        "factor_carga": factor_carga,
        "energia_activa_brg_mwh": energia_brg,
        "precio_potencia_usd_kw": precio_potencia_usd_kw,
        "importe_potencia_usd": importe_potencia_usd,
        "importe_energia_usd": importe_energia_usd,
        "total_usd": total_usd_final,
        "peaje_principal_soles": peaje_principal_soles,
        "peaje_principal_precio_kw": precio_peaje_principal,
        "peajes_secundarios_soles": round(peajes_secundarios, 2),
        "cargo_fijo_soles": cargo_fijo,
        "cargo_mantenimiento_soles": cargo_mantenimiento,
        "alumbrado_soles": alumbrado_soles,
        "vad_hp_soles": vad_hp_soles,
        "vad_hp_precio_kw": vad_hp_precio_kw,
        "vad_hfp_soles": vad_hfp_soles,
        "vad_hfp_precio_kw": vad_hfp_precio_kw,
        "reactiva_exceso_kvarh": reactiva_exceso_kvarh,
        "reactiva_exceso_soles": reactiva_exceso_soles,
        "otros_soles": otros_soles,
        "subtotal_peajes_soles": subtotal_peajes,
        "total_peajes_soles": total_peajes_soles,
        "fose_soles": fose_soles,
        "fose_total_con_igv_soles": fose_total_con_igv,
        "ler_soles": ler_soles,
        "fise_soles": fise_soles,
        "total_soles_parte": total_soles_parte,
        "total_soles": round(total_usd_final * tc + total_soles_parte, 2),
    }


def a_campos(raw: dict, tc: float) -> dict:
    """Recibo Kallpa completo -> CamposRecibo normalizado del contrato."""
    return {
        "mes": raw["mes"],
        "total_soles": raw["total_soles"],
        "energia_total_mwh": raw["energia_total_mwh"],
        "precio_energia_usd_mwh": raw["precio_energia_usd_mwh"],
        "demanda_max_hfp_kw": raw["demanda_max_hfp_kw"],
        "potencia_contratada_hfp_kw": raw["potencia_contratada_hfp_kw"],
        "demanda_coincidente_kw": raw["demanda_coincidente_kw"],
        "demanda_coincidente_fecha": raw["demanda_coincidente_fecha"],
        # Mismo costo por kW-mes que usa H1 en pipeline/04_hallazgos.py
        "costo_potencia_soles_kw": round(
            raw["precio_potencia_usd_kw"] * tc + raw["peaje_principal_precio_kw"] + raw["vad_hp_precio_kw"], 4),
        "reactiva_exceso_soles": raw["reactiva_exceso_soles"],
    }


def detalle(raw: dict, tc: float) -> dict:
    """Recibo Kallpa completo -> ReciboDetalle con los cargos reales agrupados
    para el gerente. Las partidas suman exactamente total_soles: lo que no se
    agrupa (IGV, fondos de ley) va a "Impuestos y fondos de ley"."""
    g = lambda k: raw.get(k) or 0.0  # noqa: E731
    cargos = [
        ("Energía (HP + HFP)", "La energía que consumiste", g("importe_energia_usd") * tc, True),
        ("Potencia HP + Peaje principal + VAD HP", "Pago por tu consumo en el pico de 7 pm",
         g("importe_potencia_usd") * tc + g("peaje_principal_soles") + g("vad_hp_soles"), True),
        ("Exceso de energía reactiva", "Cargo por mal uso de energía (reactiva)", g("reactiva_exceso_soles"), True),
        ("Peajes secundarios + VAD HFP", "Uso de la red de distribución", g("peajes_secundarios_soles") + g("vad_hfp_soles"), False),
        ("Alumbrado público + cargo fijo + mantenimiento", "Alumbrado público y cargos fijos",
         g("alumbrado_soles") + g("cargo_fijo_soles") + g("cargo_mantenimiento_soles"), False),
    ]
    resto = g("total_soles") - sum(c[2] for c in cargos)
    if resto > 0.5:
        cargos.append(("IGV, LER, FISE y otros", "Impuestos y fondos de ley", resto, False))
    return {
        "mock": False, "mes": raw["mes"], "total_soles": raw["total_soles"],
        "cargos": [{"concepto": a, "concepto_simple": b, "monto_soles": round(m, 2), "controlable": k,
                    "asignacion": []} for a, b, m, k in cargos],
    }
