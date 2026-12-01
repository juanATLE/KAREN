# -*- coding: utf-8 -*-
"""Extrae datos reales de los 6 recibos Kallpa (PDF) a data/recibos.csv
segun specs/01-datos.md. Requiere pymupdf (pip install pymupdf).
"""
import csv
import json
import re
from pathlib import Path

import fitz

DATA = Path(__file__).resolve().parent.parent / "data"
TC = 3.50  # D8: parametro, no constante enterrada (ver config.yaml)

MESES = {
    "Abril": "04", "Mayo": "05", "Junio": "06", "Julio": "07",
    "Agosto": "08", "Setiembre": "09",
}

FILES = [
    "Abr 2026 - Kallpa (Salaverry) (2).pdf",
    "MAY 2026 - Kallpa (Salaverry) (5).pdf",
    "JUN 2026 - Kallpa (Salaverry) (1).pdf",
    "JUL 2026 - Kallpa (Salaverry).pdf",
    "AGO 2026 - Kallpa (Salaverry).pdf",
    "SET 2026 - Kallpa (Salaverry) (1).pdf",
]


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


NUM_RE = re.compile(r"^-?[\d,]+\.?\d*$")
FECHA_RE = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$")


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


def extract_one(path: Path) -> dict:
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
        vals = nums_in(row)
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
        "total_soles": round(total_usd_final * TC + total_soles_parte, 2),
    }


def main():
    registros = [extract_one(DATA / fname) for fname in FILES]
    for r in registros:
        print(r["mes"], "OK -> total S/", r["total_soles"])
    registros.sort(key=lambda r: r["mes"])

    out_csv = DATA / "recibos.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(registros[0].keys()))
        w.writeheader()
        w.writerows(registros)
    print("CSV ->", out_csv)

    out_json = DATA / "recibos_detalle.json"
    out_json.write_text(json.dumps(registros, ensure_ascii=False, indent=2), encoding="utf-8")
    print("JSON ->", out_json)


if __name__ == "__main__":
    main()
