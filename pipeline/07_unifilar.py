# -*- coding: utf-8 -*-
"""Construye data/unifilar.json + data/static/unifilar.png: topologia real del
DWG (Layout3, "Esquema Electrico General") simplificada a 4 niveles segun
specs/06-unifilar-grafo.md, con consumo real (data/agg_mensual.parquet) y
estado derivado de data/hallazgos.json. Requiere matplotlib y duckdb.

Simplificaciones respecto al DWG completo (ver specs/06, nota de datos):
- TTA-TR1 (transferencia automatica) no se dibuja: su "Red Normal" es un
  duplicado de lo que ya mide TGE-TR1 (~29 000 vs ~30 500 kWh/mes promedio,
  confirmado contra el CSV). TGE-TR1 queda colgado directo de TR-1.
- Los bancos de condensadores no son nodos de consumo (no tienen kWh propio);
  quedan documentados en specs/02-hallazgos.md (H2), no en este grafo.
- Requiere 02_base.py, 03_aggregates.py y 04_hallazgos.py ya corridos.
"""
import json
import textwrap
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

DATA = Path(__file__).resolve().parent.parent / "data"
OUT_JSON = DATA / "unifilar.json"
OUT_PNG = DATA / "static" / "unifilar.png"

con = duckdb.connect()
AGG = str(DATA / "agg_mensual.parquet")


def kwh_prom(tablero: str, punto: str) -> float:
    r = con.execute(f"SELECT AVG(kwh_mes) FROM '{AGG}' WHERE tablero=? AND punto=?", [tablero, punto]).fetchone()[0]
    return round(r, 1) if r else 0.0


KWH_TG_TR1 = kwh_prom("Tableros TG-TR1 Iluminación", "Llave general TG-TR1")
KWH_TGE_TR1 = kwh_prom("Tableros TGE-TR1", "Llave General TGE-TR1")
KWH_TG_TR2 = kwh_prom("TG-TR2 (TF-AA) - HVAC", "TG-TR2 (TF-AA)")
KWH_TD_A1 = kwh_prom("Tableros TG-TR1 Iluminación", "Tablero TD-A1 (Alumbrado Primer Piso)")
KWH_TD_A2 = kwh_prom("Tableros TG-TR1 Iluminación", "Tablero TD-A2 (Alumbrado Segundo Piso)")
KWH_TD_A3 = kwh_prom("Tableros TG-TR1 Iluminación", "Tablero TD-A3 (Alumbrado  Tercer Piso)")
KWH_TD_A4 = kwh_prom("Tableros TG-TR1 Iluminación", "Tablero TD-A4 (Alumbrado Cuarto Piso)")
KWH_TD_FE = kwh_prom("Tableros TGE-TR1", "Tablero TD-FE")
KWH_CH1 = kwh_prom("TG-TR2 (TF-AA) - HVAC", "Chiller 1")
KWH_CH2 = kwh_prom("TG-TR2 (TF-AA) - HVAC", "Chiller 2")
KWH_SUBTD = kwh_prom("TG-TR2 (TF-AA) - HVAC", "SUBTD TG-TR2 (TF-AA1)")
KWH_BAHP = kwh_prom("TG-TR2 (TF-AA) - HVAC", "TF-BAHP")
KWH_BAHS = kwh_prom("TG-TR2 (TF-AA) - HVAC", "TF-BAHS")
KWH_UMAS1 = kwh_prom("TG-TR2 (TF-AA) - HVAC", "TF-UMAS 1")
KWH_UMAS2 = kwh_prom("TG-TR2 (TF-AA) - HVAC", "TF-UMAS 2")
KWH_VM = kwh_prom("TG-TR2 (TF-AA) - HVAC", "TF-VM")

# S//kWh promedio: gasto total del recibo / Energia Activa BRG, abr-set 2026
# (misma cuenta que specs/06 usa para el mock, aqui con los valores reales).
import csv as _csv

with (DATA / "recibos.csv").open(encoding="utf-8") as f:
    _recibos = list(_csv.DictReader(f))
GASTO_PROM = sum(float(r["total_soles"]) for r in _recibos) / len(_recibos)
KWH_BRG_PROM = sum(float(r["energia_activa_brg_mwh"]) for r in _recibos) / len(_recibos) * 1000
TARIFA = GASTO_PROM / KWH_BRG_PROM  # ~0.635 S//kWh


def soles(kwh: float) -> float:
    return round(kwh * TARIFA)


# Hallazgos reales -> severidad por tablero, para pintar el estado del nodo.
hallazgos_data = json.loads((DATA / "hallazgos.json").read_text(encoding="utf-8"))["hallazgos"]
SEVERIDAD_POR_TABLERO: dict[str, str] = {}
for h in hallazgos_data:
    for tid in h["tableros"]:
        actual = SEVERIDAD_POR_TABLERO.get(tid)
        if h["severidad"] == "alta" or actual is None or (h["severidad"] == "media" and actual != "alta"):
            if actual != "alta":
                SEVERIDAD_POR_TABLERO[tid] = h["severidad"]


def estado_de(node_id: str, tiene_medidor: bool) -> str:
    sev = SEVERIDAD_POR_TABLERO.get(node_id)
    if sev == "alta":
        return "rojo"
    if sev == "media":
        return "amarillo"
    return "verde" if tiene_medidor else "gris"


# id, nombre (tecnico), nombre_simple, tipo, padre, categoria, tiene_medidor,
# capacidad, consumo_mes_kwh (None si se calcula despues)
NODES = [
    ("ACOM", "Acometida 22.9 kV (desde S.E. Centro Comercial)", "Entrada de energía",
     "acometida", None, None, False, None, None),

    ("TR-1", "TR-1 — Celda de Transformación N°1 (Tienda)", "Transformador 1",
     "transformador", "ACOM", None, False, "630 kVA", None),
    ("TR-2", "TR-2 — Celda de Transformación N°2 (Aire Acondicionado)", "Transformador 2",
     "transformador", "ACOM", None, False, "1250 kVA", None),

    ("TG-TR1", "Tablero General TR1 (Masterpact 1250/5A)", "Tablero principal — Tienda",
     "tablero_general", "TR-1", "iluminacion", True, "1250 A", KWH_TG_TR1),
    ("TGE-TR1", "Tablero General TGE-TR1 (Emergencia)", "Tablero de emergencia",
     "tablero_general", "TR-1", "emergencia", True, None, KWH_TGE_TR1),
    ("TG-TR2(TF-AA)", "TG-TR2 (TF-AA) — HVAC (Masterpact 2000/5A)",
     "Tablero principal — Aire acondicionado", "tablero_general", "TR-2", "climatizacion",
     True, "2000 A", KWH_TG_TR2),

    ("TD-A1", "Tablero TD-A1 (Alumbrado Primer Piso)", "Iluminación — Primer piso",
     "tablero", "TG-TR1", "iluminacion", True, None, KWH_TD_A1),
    ("TD-A2", "Tablero TD-A2 (Alumbrado Segundo Piso)", "Iluminación — Segundo piso",
     "tablero", "TG-TR1", "iluminacion", True, None, KWH_TD_A2),
    ("TD-A3", "Tablero TD-A3 (Alumbrado Tercer Piso)", "Iluminación — Tercer piso",
     "tablero", "TG-TR1", "iluminacion", True, None, KWH_TD_A3),
    ("TD-A4", "Tablero TD-A4 (Alumbrado Cuarto Piso)", "Iluminación — Cuarto piso",
     "tablero", "TG-TR1", "iluminacion", True, None, KWH_TD_A4),

    ("TD-FE", "Tablero TD-FE", "Circuito de emergencia", "tablero", "TGE-TR1",
     "emergencia", True, None, KWH_TD_FE),

    ("CH1", "Chiller 1", "Enfriador 1", "carga", "TG-TR2(TF-AA)", "climatizacion", True, None, KWH_CH1),
    ("CH2", "Chiller 2", "Enfriador 2", "carga", "TG-TR2(TF-AA)", "climatizacion", True, None, KWH_CH2),
    ("SUBTD-TFAA1", "SUBTD TG-TR2 (TF-AA1)", "Subtablero — Aire acondicionado",
     "tablero", "TG-TR2(TF-AA)", "climatizacion", True, None, KWH_SUBTD),
    ("TF-BAHP", "TF-BAHP", "Bomba de agua helada (principal)", "carga",
     "TG-TR2(TF-AA)", "agua", True, None, KWH_BAHP),
    ("TF-BAHS", "TF-BAHS", "Bomba de agua helada (secundaria)", "carga",
     "TG-TR2(TF-AA)", "agua", True, None, KWH_BAHS),
    ("TF-UMAS-1", "TF-UMAS 1", "Ventilación — Unidad 1", "carga", "TG-TR2(TF-AA)",
     "ventilacion", True, None, KWH_UMAS1),
    ("TF-UMAS-2", "TF-UMAS 2", "Ventilación — Unidad 2", "carga", "TG-TR2(TF-AA)",
     "ventilacion", True, None, KWH_UMAS2),
    ("TF-VM", "TF-VM", "Ventilador mecánico", "carga", "TG-TR2(TF-AA)",
     "ventilacion", True, None, KWH_VM),
]

# Nodo virtual "no medido" = lo que factura el recibo (BRG) menos lo que
# miden los 3 generales (D4: consumo no medido = general - hijos medidos,
# aplicado aqui al total de la tienda).
kwh_no_medido = max(0.0, KWH_BRG_PROM - (KWH_TG_TR1 + KWH_TGE_TR1 + KWH_TG_TR2))
NODES.append((
    "NO-MEDIDO", "Consumo no medido (resto de tableros sin submedidor)", "Sin medidor",
    "carga", "ACOM", "no_medido", False, None, kwh_no_medido,
))

by_id = {n[0]: n for n in NODES}
children: dict[str | None, list[str]] = {}
for n in NODES:
    children.setdefault(n[4], []).append(n[0])

# ---- consumo de TR-1/TR-2 = suma de sus tableros generales (igual que el mock) ----
kwh_tr1 = KWH_TG_TR1 + KWH_TGE_TR1
kwh_tr2 = KWH_TG_TR2
kwh_por_nodo = {nid: (n[8] if n[8] is not None else 0.0) for nid, n in by_id.items()}
kwh_por_nodo["TR-1"] = kwh_tr1
kwh_por_nodo["TR-2"] = kwh_tr2
kwh_por_nodo["ACOM"] = KWH_BRG_PROM

TOTAL_MES_SOLES = soles(KWH_BRG_PROM)

# en_revision: suma de hijos medidos > el propio nodo (pinzas mal calibradas)
EN_REVISION = set()
for nid, kids in children.items():
    if nid is None or not kids:
        continue
    suma_hijos = sum(kwh_por_nodo.get(k, 0.0) for k in kids)
    propio = kwh_por_nodo.get(nid, 0.0)
    if propio and suma_hijos > propio * 1.01:
        EN_REVISION.add(nid)

depth = {"ACOM": 0}


def compute_depth(nid):
    for c in children.get(nid, []):
        depth[c] = depth[nid] + 1
        compute_depth(c)


compute_depth("ACOM")

# NO-MEDIDO cuelga de ACOM (para el enlace) pero visualmente va en la columna
# 3, junto a las demas cargas -- su "nivel" (columna) no es su profundidad
# real en el arbol. Ver specs/06-unifilar-grafo.md y mocks/unifilar.json,
# donde el nodo NO-MED tiene el mismo tratamiento.
NIVEL_OVERRIDE = {"NO-MEDIDO": 3}

order = []


def dfs(nid):
    order.append(nid)
    for c in children.get(nid, []):
        dfs(c)


dfs("ACOM")

LEAF_GAP = 200
TOP_MARGIN = 70
ROW_HEIGHT = 190

leaf_order = [nid for nid in order if not children.get(nid)]
x_pos = {nid: i * LEAF_GAP + 90 for i, nid in enumerate(leaf_order)}


def compute_x(nid):
    kids = children.get(nid, [])
    if not kids:
        return x_pos[nid]
    xs = [compute_x(k) for k in kids]
    x_pos[nid] = sum(xs) / len(xs)
    return x_pos[nid]


compute_x("ACOM")

positions = {nid: (round(x_pos[nid]), TOP_MARGIN + depth[nid] * ROW_HEIGHT) for nid in order}
ANCHO = max(x for x, y in positions.values()) + 110
ALTO = max(y for x, y in positions.values()) + 90

nodos = []
n_alertas = 0
for nid in order:
    _, nombre, nombre_simple, tipo, padre, categoria, tiene_medidor, capacidad, _kwh = by_id[nid]
    x, y = positions[nid]
    kwh = kwh_por_nodo.get(nid, 0.0)
    soles_nodo = soles(kwh)
    estado = estado_de(nid, tiene_medidor)
    if estado in ("rojo", "amarillo"):
        n_alertas += 1
    nodos.append({
        "id": nid,
        "nombre": nombre,
        "nombre_simple": nombre_simple,
        "tipo": tipo,
        "padre": padre,
        "x": x,
        "y": y,
        "estado": estado,
        "tiene_medidor": tiene_medidor,
        "capacidad": capacidad,
        "consumo_mes_soles": soles_nodo,
        "hallazgos": [h["id"] for h in hallazgos_data if nid in h["tableros"]],
        "nivel": NIVEL_OVERRIDE.get(nid, depth[nid]),
        "categoria": categoria,
        "consumo_mes_kwh": round(kwh, 1),
        "pct_total": round(soles_nodo / TOTAL_MES_SOLES * 100, 1) if TOTAL_MES_SOLES else 0,
        "en_revision": nid in EN_REVISION,
    })

data = {
    "mock": False,
    "imagen_url": "/static/unifilar.png",
    "ancho": ANCHO,
    "alto": ALTO,
    "total_mes_soles": TOTAL_MES_SOLES,
    "n_alertas": n_alertas,
    "nodos": nodos,
}
OUT_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print("JSON ->", OUT_JSON, "ancho x alto:", ANCHO, ALTO, "nodos:", len(nodos), "n_alertas:", n_alertas)
print("en_revision:", EN_REVISION, "| tarifa S//kWh:", round(TARIFA, 4))

# ---- Imagen de fondo (legado; el frontend nuevo calcula su propio SVG) ----
fig = plt.figure(figsize=(ANCHO / 100, ALTO / 100), dpi=100)
ax = fig.add_axes((0, 0, 1, 1))
ax.set_xlim(0, ANCHO)
ax.set_ylim(0, ALTO)
ax.invert_yaxis()
ax.axis("off")

BOX_W, BOX_H = 175, 56
FILL = {
    "acometida": "#374151",
    "transformador": "#1d4ed8",
    "tablero_general": "#0f766e",
    "tablero": "#64748b",
    "carga": "#9ca3af",
}

for nid in order:
    x, y = positions[nid]
    padre = by_id[nid][4]
    if padre:
        px, py = positions[padre]
        ax.plot([px, px, x], [py + BOX_H / 2, y - BOX_H / 2, y - BOX_H / 2],
                color="#9aa3af", linewidth=1.2, zorder=1)

for nid in order:
    x, y = positions[nid]
    tipo = by_id[nid][3]
    nombre_simple = by_id[nid][2]
    color = FILL.get(tipo, "#9ca3af")
    box = FancyBboxPatch((x - BOX_W / 2, y - BOX_H / 2), BOX_W, BOX_H,
                          boxstyle="round,pad=0.02,rounding_size=4",
                          linewidth=0.8, edgecolor="#1f2937",
                          facecolor=color, alpha=0.85, zorder=2)
    ax.add_patch(box)
    wrapped = "\n".join(textwrap.wrap(nombre_simple, width=18, max_lines=3, placeholder="…"))
    ax.text(x, y, wrapped, ha="center", va="center", fontsize=6.5,
            color="white", linespacing=1.3, zorder=3)

OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_PNG, dpi=100, bbox_inches=None, pad_inches=0)
print("PNG ->", OUT_PNG)
