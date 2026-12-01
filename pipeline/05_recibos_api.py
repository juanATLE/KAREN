# -*- coding: utf-8 -*-
"""Arma data/recibos_api.json (lista ReciboMes para /api/recibos) a partir
de data/recibos.csv. Requiere haber corrido 01_recibos.py antes.
"""
import csv
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
TC = 3.50

with (DATA / "recibos.csv").open(encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

meses = [{
    "mes": r["mes"],
    "energia_mwh": float(r["energia_total_mwh"]),
    "precio_energia_usd_mwh": float(r["precio_energia_usd_mwh"]),
    "demanda_coincidente_kw": float(r["demanda_coincidente_kw"]),
    "demanda_max_hfp_kw": float(r["demanda_max_hfp_kw"]),
    "potencia_contratada_kw": float(r["potencia_contratada_hfp_kw"]),
    "reactiva_exceso_soles": float(r["reactiva_exceso_soles"]),
    "total_usd": float(r["total_usd"]),
    "total_soles_parte": float(r["total_soles_parte"]),
    "total_soles": float(r["total_soles"]),
} for r in rows]

out = {"mock": False, "tc_supuesto": TC, "meses": meses}
(DATA / "recibos_api.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("OK -> data/recibos_api.json")
