# -*- coding: utf-8 -*-
"""Arma data/resumen.json (vista 1 del frontend) combinando recibos.csv y
hallazgos.json. Requiere haber corrido 01_recibos.py y 04_hallazgos.py antes.
"""
import csv
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"

with (DATA / "recibos.csv").open(encoding="utf-8") as f:
    totales = [float(r["total_soles"]) for r in csv.DictReader(f)]
gasto_prom = sum(totales) / len(totales)
variacion_pct = (totales[-1] - totales[0]) / totales[0] * 100

hallazgos = json.loads((DATA / "hallazgos.json").read_text(encoding="utf-8"))["hallazgos"]
ahorro_h = [h for h in hallazgos if h["tipo"] == "ahorro" and h["ahorro_anual_soles"]]
ahorro_min = sum(h["ahorro_anual_soles"]["min"] for h in ahorro_h)
ahorro_max = sum(h["ahorro_anual_soles"]["max"] for h in ahorro_h)
top_ids = [h["id"] for h in sorted(ahorro_h, key=lambda h: h["ahorro_anual_soles"]["max"], reverse=True)[:3]]

resumen = {
    "mock": False,
    "tienda": "Tiendas Peruanas – Salaverry",
    "periodo": "abr–set 2026",
    "ahorro_anual_soles": {"min": round(ahorro_min, -2), "max": round(ahorro_max, -2)},
    "gasto_mensual_promedio_soles": round(gasto_prom, 2),
    "variacion_gasto_pct": round(variacion_pct, 1),
    "mensaje_principal": (
        f"Tu recibo casi se duplicó desde abril aunque consumes menos. "
        f"Hay {len(ahorro_h)} cosas que puedes corregir esta semana."
    ),
    "top_hallazgos": top_ids,
}
(DATA / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(resumen, ensure_ascii=False, indent=2))
