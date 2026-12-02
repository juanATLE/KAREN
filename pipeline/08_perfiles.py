"""Perfil real por nodo del unifilar -> data/perfiles.json (contrato: Perfil).

Para cada nodo con medidor arma:
- perfil_24h: potencia promedio por hora (kW), laborable vs fin de semana,
  desde data/agg_horario.parquet (ya en kW, ver 03_aggregates.py).
- mensual: kWh por mes desde data/agg_mensual.parquet y su equivalente en
  soles con la misma tarifa promedio que usa 07_unifilar.py.

Nodos agregados (TR-1, TR-2, ACOM) suman sus tableros generales medidos.
NO-MEDIDO no tiene medidor: no se incluye y el backend devuelve el perfil de
ejemplo marcado mock=true.

Requiere: 03_aggregates.py y data/recibos.csv (01_recibos.py).
"""
import csv
import json
from pathlib import Path

import duckdb

DATA = Path(__file__).resolve().parent.parent / "data"
HORARIO = str(DATA / "agg_horario.parquet")
MENSUAL = str(DATA / "agg_mensual.parquet")
OUT = DATA / "perfiles.json"

ILU = "Tableros TG-TR1 Iluminación"
EME = "Tableros TGE-TR1"
HVAC = "TG-TR2 (TF-AA) - HVAC"

# id de nodo (mismo que 07_unifilar.py) -> puntos de medicion (tablero, punto)
GENERALES = {
    "TG-TR1": [(ILU, "Llave general TG-TR1")],
    "TGE-TR1": [(EME, "Llave General TGE-TR1")],
    "TG-TR2(TF-AA)": [(HVAC, "TG-TR2 (TF-AA)")],
}
PUNTOS: dict[str, list[tuple[str, str]]] = {
    **GENERALES,
    "TR-1": GENERALES["TG-TR1"] + GENERALES["TGE-TR1"],
    "TR-2": GENERALES["TG-TR2(TF-AA)"],
    "ACOM": GENERALES["TG-TR1"] + GENERALES["TGE-TR1"] + GENERALES["TG-TR2(TF-AA)"],
    "TD-A1": [(ILU, "Tablero TD-A1 (Alumbrado Primer Piso)")],
    "TD-A2": [(ILU, "Tablero TD-A2 (Alumbrado Segundo Piso)")],
    "TD-A3": [(ILU, "Tablero TD-A3 (Alumbrado  Tercer Piso)")],
    "TD-A4": [(ILU, "Tablero TD-A4 (Alumbrado Cuarto Piso)")],
    "TD-FE": [(EME, "Tablero TD-FE")],
    "CH1": [(HVAC, "Chiller 1")],
    "CH2": [(HVAC, "Chiller 2")],
    "SUBTD-TFAA1": [(HVAC, "SUBTD TG-TR2 (TF-AA1)")],
    "TF-BAHP": [(HVAC, "TF-BAHP")],
    "TF-BAHS": [(HVAC, "TF-BAHS")],
    "TF-UMAS-1": [(HVAC, "TF-UMAS 1")],
    "TF-UMAS-2": [(HVAC, "TF-UMAS 2")],
    "TF-VM": [(HVAC, "TF-VM")],
}

with (DATA / "recibos.csv").open(encoding="utf-8") as f:
    recibos = list(csv.DictReader(f))
GASTO_PROM = sum(float(r["total_soles"]) for r in recibos) / len(recibos)
KWH_BRG_PROM = sum(float(r["energia_activa_brg_mwh"]) for r in recibos) / len(recibos) * 1000
TARIFA = GASTO_PROM / KWH_BRG_PROM

con = duckdb.connect()


def filtro(puntos):
    cond = " OR ".join("(tablero = ? AND punto = ?)" for _ in puntos)
    params = [x for par in puntos for x in par]
    return cond, params


def perfil(nid: str, puntos) -> dict:
    cond, params = filtro(puntos)
    # Suma entre puntos (nodos agregados) del promedio por hora de cada uno.
    filas = con.execute(
        f"SELECT CAST(hora AS INTEGER), es_finde, SUM(p_kw_prom) FROM '{HORARIO}' "
        f"WHERE {cond} GROUP BY 1, 2", params,
    ).fetchall()
    lab = {h: v for h, finde, v in filas if not finde}
    fds = {h: v for h, finde, v in filas if finde}
    horas = list(range(24))

    meses_f = con.execute(
        f"SELECT mes, SUM(kwh_mes) FROM '{MENSUAL}' WHERE {cond} GROUP BY 1 ORDER BY 1", params,
    ).fetchall()
    return {
        "mock": False,
        "tablero_id": nid,
        "perfil_24h": {
            "horas": horas,
            # max(0, ...): ruido del medidor da -0.1 kW con el equipo apagado.
            "laborable": [round(max(0.0, lab.get(h) or 0.0), 1) for h in horas],
            "fin_de_semana": [round(max(0.0, fds.get(h) or 0.0), 1) for h in horas],
        },
        "mensual": {
            "meses": [m for m, _ in meses_f],
            "kwh": [round(k or 0.0, 1) for _, k in meses_f],
            "soles": [round((k or 0.0) * TARIFA) for _, k in meses_f],
        },
    }


salida = {nid: perfil(nid, pts) for nid, pts in PUNTOS.items()}
OUT.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")

for nid, p in salida.items():
    lab = p["perfil_24h"]["laborable"]
    pico = max(range(24), key=lambda h: lab[h])
    print(f"{nid:15s} pico {lab[pico]:7.1f} kW a las {pico:2d}h | 19h {lab[19]:7.1f} kW | min {min(lab):6.1f}")
print(f"\nlisto: {OUT} ({len(salida)} nodos)")
