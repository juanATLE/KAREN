# -*- coding: utf-8 -*-
"""Calcula H1-H5 con datos reales (data/recibos.csv + data/base.parquet +
data/agg_mensual.parquet) segun specs/02-hallazgos.md, y escribe
data/hallazgos.json con el esquema Hallazgo de contracts/openapi.yaml.

Requiere haber corrido antes: 01_recibos.py, 02_base.py, 03_aggregates.py.
"""
import csv
import json
import math
from pathlib import Path

import duckdb

DATA = Path(__file__).resolve().parent.parent / "data"
BASE = str(DATA / "base.parquet")
AGG_MES = str(DATA / "agg_mensual.parquet")
TC = 3.50  # D8: parametro (ver config.yaml)

MESES = ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09"]

with (DATA / "recibos.csv").open(encoding="utf-8") as f:
    recibos = {r["mes"]: r for r in csv.DictReader(f)}
    for r in recibos.values():
        for k, v in r.items():
            if k != "mes" and "fecha" not in k:
                r[k] = float(v)

con = duckdb.connect()
# "Potencia activa total" viene en MW para casi todos los puntos, salvo los
# tableros de iluminacion (TD-A1..A4) y TD-FE que ya vienen en kW (ver
# pipeline/03_aggregates.py y specs/05-plan.md, pendientes resueltos).
KW_NATIVO = (
    "'Tablero TD-A1 (Alumbrado Primer Piso)',"
    "'Tablero TD-A2 (Alumbrado Segundo Piso)',"
    "'Tablero TD-A3 (Alumbrado  Tercer Piso)',"
    "'Tablero TD-A4 (Alumbrado Cuarto Piso)',"
    "'Tablero TD-FE'"
)
con.execute(f"""
CREATE VIEW base AS
SELECT ts, tablero, punto,
  p_kw * (CASE WHEN punto IN ({KW_NATIVO}) THEN 1.0 ELSE 1000.0 END) AS p_kw
FROM '{BASE}'
""")

RAMA_AA = ("TG-TR2 (TF-AA) - HVAC", "TG-TR2 (TF-AA)")
RAMA_LUZ = ("Tableros TG-TR1 Iluminación", "Llave general TG-TR1")
RAMA_EMERG = ("Tableros TGE-TR1", "Llave General TGE-TR1")


def peak_power(tablero, punto, ts_coincidente):
    return con.execute("""
        SELECT AVG(p_kw) FROM base WHERE tablero=? AND punto=?
          AND ts BETWEEN ?::TIMESTAMP - INTERVAL 15 MINUTE AND ?::TIMESTAMP + INTERVAL 15 MINUTE
    """, [tablero, punto, ts_coincidente, ts_coincidente]).fetchone()[0]


def fecha_iso(fecha_str):
    # "14/04/2026 19:00" -> "2026-04-14 19:00"
    d, hm = fecha_str.split(" ")
    dd, mm, yyyy = d.split("/")
    return f"{yyyy}-{mm.zfill(2)}-{dd.zfill(2)} {hm}"


hallazgos = []

# ============================= H1 · Pico 19h =============================
pk_aa, pk_luz, pk_emerg = [], [], []
for mes in MESES:
    ts = fecha_iso(recibos[mes]["demanda_coincidente_fecha"])
    pk_aa.append(peak_power(*RAMA_AA, ts))
    pk_luz.append(peak_power(*RAMA_LUZ, ts))
    pk_emerg.append(peak_power(*RAMA_EMERG, ts))

red_aa = [0.25 * p for p in pk_aa]    # HVAC: 20-30% factible -> se usa 25%
red_luz = [0.10 * p for p in pk_luz]  # Iluminación: 10% factible
red_total = [a + l for a, l in zip(red_aa, red_luz)]

costo_kw_mes = [
    recibos[m]["precio_potencia_usd_kw"] * TC
    + recibos[m]["peaje_principal_precio_kw"]
    + recibos[m]["vad_hp_precio_kw"]
    for m in MESES
]
costo_pico_mes = [r * c for r, c in zip(red_total, costo_kw_mes)]
ahorro_anual_h1 = sum(costo_pico_mes) / len(MESES) * 12

hallazgos.append({
    "id": "H1",
    "titulo": "Lo que pagas por el pico de las 7 pm",
    "tipo": "ahorro",
    "categoria": "pico_19h",
    "severidad": "alta",
    "ahorro_anual_soles": {"min": round(ahorro_anual_h1 * 0.8, -2), "max": round(ahorro_anual_h1 * 1.2, -2)},
    "inversion_soles": {"min": 0, "max": 3000},
    "retorno_meses": 1,
    "explicacion_simple": (
        "Cada mes te cobran un cargo fijo según cuánta energía usas justo en el momento "
        "más caro del país (el 'pico de las 7 pm'). El aire acondicionado por sí solo ya "
        "representa la mitad de ese pico."
    ),
    "accion": {
        "que": "Pre-enfriar con los chillers antes de las 6 pm y bajar su carga entre 6:45 y 7:15 pm; "
               "apagar iluminación no esencial en ese mismo rango.",
        "responsable": "Jefe de mantenimiento",
        "plazo": "esta semana",
    },
    "evidencia": {
        "tipo_grafico": "barras",
        "titulo": "Potencia en el momento del pico, por rama (kW)",
        "eje_x": MESES,
        "unidad": "kW",
        "series": [
            {"nombre": "Aire acondicionado", "valores": [round(x, 1) for x in pk_aa]},
            {"nombre": "Iluminación y otros", "valores": [round(x, 1) for x in pk_luz]},
            {"nombre": "Tablero de emergencia", "valores": [round(x, 1) for x in pk_emerg]},
        ],
        "resaltar": [MESES[-1]],
    },
    "tableros": ["TG-TR2(TF-AA)", "TG-TR1"],
    "confianza": "media",
    "supuestos": [
        f"Tipo de cambio {TC}",
        "Reducción factible: 20-30% en aire acondicionado (se usó 25%), 10% en iluminación",
        "Costo por kW-mes = precio potencia (US$->S/) + peaje principal + VAD hora punta, de cada recibo",
        "Potencia medida en ventana de +-15 min alrededor de la hora coincidente que reporta cada recibo",
        "El tablero de emergencia (TGE-TR1) no se incluye en la reducción: alimenta seguridad/servidores",
    ],
})

# ============================= H2 · Reactiva =============================
def fp_mensual(tablero, punto):
    out = {}
    for mes, kwh, kvarh in con.execute(f"""
        SELECT mes, kwh_mes, kvarh_mes FROM '{AGG_MES}' WHERE tablero=? AND punto=?
    """, [tablero, punto]).fetchall():
        fp = kwh / math.sqrt(kwh**2 + kvarh**2)
        exceso_kvarh = max(0.0, kvarh - 0.30 * kwh)
        out[mes] = (fp, exceso_kvarh)
    return out


fp_aa = fp_mensual(*RAMA_AA)
fp_luz = fp_mensual(*RAMA_LUZ)
fp_emerg = fp_mensual(*RAMA_EMERG)

serie_reactiva = [recibos[m]["reactiva_exceso_soles"] for m in MESES]
ahorro_anual_h2 = sum(serie_reactiva) * 2  # 6 meses observados -> anualizado

total_exceso_aa = sum(fp_aa[m][1] for m in MESES)
total_exceso_otros = sum(fp_luz[m][1] for m in MESES) + sum(fp_emerg[m][1] for m in MESES)
pct_aa = 100 * total_exceso_aa / (total_exceso_aa + total_exceso_otros) if (total_exceso_aa + total_exceso_otros) else 0

hallazgos.append({
    "id": "H2",
    "titulo": "Cargo por mal uso de energía (reactiva)",
    "tipo": "ahorro",
    "categoria": "reactiva",
    "severidad": "media",
    "ahorro_anual_soles": {"min": round(ahorro_anual_h2 * 0.9, -2), "max": round(ahorro_anual_h2 * 1.1, -2)},
    "inversion_soles": {"min": 1500, "max": 5000},
    "retorno_meses": round(1500 / (ahorro_anual_h2 / 12), 1) if ahorro_anual_h2 else None,
    "explicacion_simple": (
        "Los motores grandes del aire acondicionado desperdician parte de la energía que reciben, "
        "como la espuma en un vaso de cerveza; la distribuidora te cobra esa espuma cada mes. "
        f"Casi todo ({round(pct_aa)}%) viene del aire acondicionado."
    ),
    "accion": {
        "que": "El tablero de aire acondicionado ya tiene un banco de condensadores de 220.8 kVAR "
               "instalado, pero no está compensando lo suficiente (factor de potencia real: 0.79-0.84, "
               "debería ser mayor a 0.96). Revisar si está operativo antes de comprar uno nuevo.",
        "responsable": "Jefe de mantenimiento",
        "plazo": "este mes",
    },
    "evidencia": {
        "tipo_grafico": "barras",
        "titulo": "Cargo por mal uso de energía (S/)",
        "eje_x": MESES,
        "unidad": "S/",
        "series": [{"nombre": "Cargo", "valores": serie_reactiva}],
    },
    "tableros": ["TG-TR2(TF-AA)"],
    "confianza": "alta",
    "supuestos": [
        "Monto mensual: dato real del recibo (Exceso de Energía Reactiva Inductiva)",
        "Anualizado x2 sobre los 6 meses observados (abr-set)",
        "Factor de potencia por rama calculado con Ea/Er del CSV: aire acondicionado "
        f"{round(sum(v[0] for v in fp_aa.values())/6,2)} vs iluminación "
        f"{round(sum(v[0] for v in fp_luz.values())/6,2)} vs emergencia "
        f"{round(sum(v[0] for v in fp_emerg.values())/6,2)}",
        "Inversión estimada para inspección/reparación del banco existente, no reemplazo completo",
    ],
})

# ============================= H3 · Tienda cerrada =============================
def kwh_noche_mensual(tablero, punto):
    rows = con.execute("""
        SELECT strftime(ts,'%Y-%m') AS mes, SUM(p_kw)/60.0 AS kwh_aprox,
          SUM(p_kw) FILTER (EXTRACT(hour FROM ts)>=23 OR EXTRACT(hour FROM ts)<7) / 60.0 AS kwh_noche
        FROM base WHERE tablero=? AND punto=? GROUP BY mes ORDER BY mes
    """, [tablero, punto]).fetchall()
    return {m: (t, n) for m, t, n in rows}


noche_luz = kwh_noche_mensual(*RAMA_LUZ)
BASELINE_RAZONABLE = 0.30  # 30% del consumo nocturno actual se asume necesario (seguridad minima)
exceso_kwh_mensual = [noche_luz[m][1] * (1 - BASELINE_RAZONABLE) for m in MESES]
precio_prom_soles_kwh = sum(recibos[m]["precio_energia_usd_mwh"] for m in MESES) / 6 * TC / 1000
ahorro_anual_h3 = sum(exceso_kwh_mensual) * precio_prom_soles_kwh * 2

pct_noche = [100 * noche_luz[m][1] / noche_luz[m][0] for m in MESES]

hallazgos.append({
    "id": "H3",
    "titulo": "Consumo con la tienda cerrada",
    "tipo": "ahorro",
    "categoria": "tienda_cerrada",
    "severidad": "media",
    "ahorro_anual_soles": {"min": round(ahorro_anual_h3 * 0.7, -2), "max": round(ahorro_anual_h3 * 1.3, -2)},
    "inversion_soles": {"min": 0, "max": 1500},
    "retorno_meses": 1,
    "explicacion_simple": (
        "Entre las 11 pm y las 7 am, el tablero de iluminación sigue consumiendo entre 5% y 13% "
        "de lo que gasta en el día, según el mes. El aire acondicionado, en cambio, casi se apaga "
        "del todo en ese horario (menos de 2%) — prueba de que sí es posible apagar del todo."
    ),
    "accion": {
        "que": "Instalar temporizadores para apagar iluminación no esencial fuera del horario de atención.",
        "responsable": "Gerente de tienda",
        "plazo": "esta semana",
    },
    "evidencia": {
        "tipo_grafico": "linea",
        "titulo": "Consumo nocturno (11pm-7am) como % del consumo del mes",
        "eje_x": MESES,
        "unidad": "%",
        "series": [{"nombre": "Iluminación", "valores": [round(p, 1) for p in pct_noche]}],
    },
    "tableros": ["TG-TR1"],
    "confianza": "baja",
    "supuestos": [
        "Horario de atención de la tienda: PENDIENTE DE CONFIRMAR con Zeia (parámetro `horario` en "
        "config.yaml). Se usó 23:00-07:00 como ventana nocturna, inferida del propio perfil de consumo "
        "(cae fuerte a las 22-23h).",
        "Línea base razonable asumida: 30% del consumo nocturno actual (seguridad/mínimo indispensable); "
        "el 70% restante se considera evitable — supuesto a validar con el equipo",
        "No incluye el tablero de emergencia (TGE-TR1): alimenta seguridad/servidores, se espera que "
        "esté encendido 24h",
        "Precio de energía promedio de los 6 meses observados",
    ],
})

# ============================= H4 · Potencia contratada =============================
dmax_hfp = [recibos[m]["demanda_max_hfp_kw"] for m in MESES]
contratada = recibos[MESES[0]]["potencia_contratada_hfp_kw"]
margenes = [1 - d / contratada for d in dmax_hfp]
mes_critico_idx = margenes.index(min(margenes))
mes_critico = MESES[mes_critico_idx]

hallazgos.append({
    "id": "H4",
    "titulo": "Estás al límite de tu potencia contratada",
    "tipo": "riesgo",
    "categoria": "potencia_contratada",
    "severidad": "alta" if min(margenes) < 0.03 else "media",
    "ahorro_anual_soles": None,
    "inversion_soles": None,
    "retorno_meses": None,
    "explicacion_simple": (
        f"En {mes_critico} llegaste a {dmax_hfp[mes_critico_idx]:.0f} de los {contratada:.0f} kW que "
        f"tienes contratados (margen de {margenes[mes_critico_idx]*100:.1f}%). Si te pasas, te multan."
    ),
    "accion": {
        "que": "Evitar encender todos los equipos grandes a la vez al mediodía y revisar el contrato de potencia.",
        "responsable": "Gerente de operaciones",
        "plazo": "este mes",
    },
    "evidencia": {
        "tipo_grafico": "barras",
        "titulo": "Demanda máxima vs contratada (kW)",
        "eje_x": MESES,
        "unidad": "kW",
        "series": [
            {"nombre": "Demanda máxima", "valores": dmax_hfp},
            {"nombre": "Contratada", "valores": [contratada] * 6},
        ],
        "resaltar": [mes_critico],
    },
    "tableros": ["TG-TR1", "TG-TR2(TF-AA)"],
    "confianza": "alta",
    "supuestos": ["Datos del recibo reales (Demanda Máxima en HFP)"],
})

# ============================= H5 · Precio energía =============================
precios = [recibos[m]["precio_energia_usd_mwh"] for m in MESES]
mwh = [recibos[m]["energia_total_mwh"] for m in MESES]
var_precio = precios[-1] / precios[0]
var_consumo = (mwh[-1] - mwh[0]) / mwh[0] * 100

hallazgos.append({
    "id": "H5",
    "titulo": "El precio de tu energía subió fuerte",
    "tipo": "contexto",
    "categoria": "precio_energia",
    "severidad": "media",
    "ahorro_anual_soles": None,
    "inversion_soles": None,
    "retorno_meses": None,
    "explicacion_simple": (
        f"Entre abril y setiembre consumiste {abs(var_consumo):.0f}% {'menos' if var_consumo<0 else 'más'}, "
        f"pero cada unidad de energía te costó {var_precio:.1f} veces más. Tu recibo no subió por tu "
        "tienda, subió por el mercado."
    ),
    "accion": {
        "que": "Revisar con Kallpa cómo se fija el precio de tu contrato de energía.",
        "responsable": "Gerente de finanzas",
        "plazo": "próxima renovación",
    },
    "evidencia": {
        "tipo_grafico": "linea",
        "titulo": "Precio de la energía (US$/MWh)",
        "eje_x": MESES,
        "unidad": "US$/MWh",
        "series": [{"nombre": "Precio", "valores": precios}],
        "resaltar": ["2026-07"],
    },
    "tableros": [],
    "confianza": "alta",
    "supuestos": ["Datos del recibo reales"],
})

out = {"mock": False, "hallazgos": hallazgos}
(DATA / "hallazgos.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("OK -> data/hallazgos.json")
for h in hallazgos:
    print(h["id"], h["titulo"], "| ahorro:", h["ahorro_anual_soles"])
