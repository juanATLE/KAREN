# -*- coding: utf-8 -*-
"""Construye data/unifilar.json + data/static/unifilar.png a partir del DWG
(Layout3, "Esquema Electrico General") revisado a mano + nombres reales del
CSV de consumo. Requiere matplotlib (pip install matplotlib).

ESTE ARCHIVO ES EL BORRADOR DEL "LLM arma JSON" DE specs/01-datos.md.
Falta la revision manual del equipo electrico (confirmar TF-BAHP/BAHS/UMAS/VM,
decidir si se incluyen el grupo electrogeno / TG-E / pisos mas profundos).
"""
import json
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

DATA = Path(__file__).resolve().parent.parent / "data"
OUT_JSON = DATA / "unifilar.json"
OUT_PNG = DATA / "static" / "unifilar.png"

# id, nombre (tecnico, del DWG/CSV), nombre_simple (para el gerente), tipo, padre,
# tiene_medidor, capacidad
NODES = [
    ("ACOM", "Acometida 22.9 kV (desde S.E. Centro Comercial)", "Entrada de energía",
     "acometida", None, False, None),

    ("TR-1", "TR-1 — Celda de Transformación N°1 (Tienda)", "Transformador 1",
     "transformador", "ACOM", False, "630 kVA"),
    ("TR-2", "TR-2 — Celda de Transformación N°2 (Aire Acondicionado)", "Transformador 2",
     "transformador", "ACOM", False, "1250 kVA"),

    ("TG-TR1", "Tablero General TR1 (Masterpact 1250/5A)", "Tablero principal — Tienda",
     "tablero_general", "TR-1", True, "1250 A"),
    ("TG-TR2(TF-AA)", "TG-TR2 (TF-AA) — HVAC (Masterpact 2000/5A)",
     "Tablero principal — Aire acondicionado", "tablero_general", "TR-2", True, "2000 A"),

    ("CC-TG-TR1", "Banco de condensadores TG-TR1 (5 escalones)",
     "Banco de condensadores — Tienda", "banco_condensadores", "TG-TR1", False, "100 kVAR"),
    ("CC-TFAA", "Banco de condensadores TG-TR2(TF-AA)",
     "Banco de condensadores — Aire acondicionado", "banco_condensadores",
     "TG-TR2(TF-AA)", False, "220.8 kVAR"),

    ("TD-A1", "Tablero TD-A1 (Alumbrado Primer Piso)", "Iluminación — Primer piso",
     "tablero", "TG-TR1", True, None),
    ("TD-A2", "Tablero TD-A2 (Alumbrado Segundo Piso)", "Iluminación — Segundo piso",
     "tablero", "TG-TR1", True, None),
    ("TD-A3", "Tablero TD-A3 (Alumbrado Tercer Piso)", "Iluminación — Tercer piso",
     "tablero", "TG-TR1", True, None),
    ("TD-A4", "Tablero TD-A4 (Alumbrado Cuarto Piso)", "Iluminación — Cuarto piso",
     "tablero", "TG-TR1", True, None),

    ("TTA-TR1", "TTA-TR1 — Transferencia Automática (Sala de Ventas)",
     "Respaldo con generador", "tablero", "TG-TR1", False, None),
    ("TTA-NORMAL", "Red Normal (TTA-TR1)", "Fuente normal", "carga", "TTA-TR1", True, None),
    ("TTA-EMERG", "Red de Emergencia (TTA-TR1)", "Fuente de emergencia (generador)",
     "carga", "TTA-TR1", True, None),
    ("TGE-TR1", "Tablero General TGE-TR1 (Emergencia)", "Tablero de emergencia",
     "tablero_general", "TTA-TR1", True, None),
    ("TD-FE", "Tablero TD-FE", "Circuito de emergencia", "tablero", "TGE-TR1", True, None),

    ("CH1", "Chiller 1", "Enfriador 1", "carga", "TG-TR2(TF-AA)", True, None),
    ("CH2", "Chiller 2", "Enfriador 2", "carga", "TG-TR2(TF-AA)", True, None),
    ("SUBTD-TFAA1", "SUBTD TG-TR2 (TF-AA1)", "Subtablero — Aire acondicionado",
     "tablero", "TG-TR2(TF-AA)", True, None),
    ("TF-BAHP", "TF-BAHP", "Bomba de agua helada (principal)", "carga",
     "TG-TR2(TF-AA)", True, None),
    ("TF-BAHS", "TF-BAHS", "Bomba de agua helada (secundaria)", "carga",
     "TG-TR2(TF-AA)", True, None),
    ("TF-UMAS-1", "TF-UMAS 1", "Ventilación — Unidad 1", "carga", "TG-TR2(TF-AA)", True, None),
    ("TF-UMAS-2", "TF-UMAS 2", "Ventilación — Unidad 2", "carga", "TG-TR2(TF-AA)", True, None),
    ("TF-VM", "TF-VM", "Ventilador mecánico", "carga", "TG-TR2(TF-AA)", True, None),
]

# -- Layout: por niveles (profundidad desde ACOM), agrupando hijos bajo su padre --
by_id = {n[0]: n for n in NODES}
children = {}
for n in NODES:
    children.setdefault(n[4], []).append(n[0])

depth = {"ACOM": 0}


def compute_depth(nid):
    for c in children.get(nid, []):
        depth[c] = depth[nid] + 1
        compute_depth(c)


compute_depth("ACOM")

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
for nid in order:
    _, nombre, nombre_simple, tipo, padre, tiene_medidor, capacidad = by_id[nid]
    x, y = positions[nid]
    nodos.append({
        "id": nid,
        "nombre": nombre,
        "nombre_simple": nombre_simple,
        "tipo": tipo,
        "padre": padre,
        "x": x,
        "y": y,
        # Placeholder hasta que los hallazgos H1-H5 asignen estado real por nodo:
        # gris = sin medidor, verde = con medidor pero sin hallazgo asignado todavia.
        "estado": "gris" if not tiene_medidor else "verde",
        "tiene_medidor": tiene_medidor,
        "capacidad": capacidad,
        "consumo_mes_soles": None,
        "hallazgos": [],
    })

data = {"mock": False, "imagen_url": "/static/unifilar.png", "ancho": ANCHO, "alto": ALTO, "nodos": nodos}
OUT_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print("JSON ->", OUT_JSON, "ancho x alto:", ANCHO, ALTO, "nodos:", len(nodos))

# ---- Imagen de fondo (simplificada, limpia) ----
# OJO: plt.subplots() deja los margenes por defecto del subplot alrededor de
# los ejes (aunque axis("off") los oculte), asi que los datos quedarian
# dibujados en una zona mas chica que el lienzo completo. El frontend ubica
# los puntos superpuestos asumiendo que (x/ancho, y/alto) mapea 1:1 al PNG
# completo, asi que los ejes tienen que ocupar TODO el lienzo (sin margenes).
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
    "banco_condensadores": "#7c3aed",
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
