# -*- coding: utf-8 -*-
"""Limpia el CSV crudo de consumo (4.5M filas) y lo proyecta a data/base.parquet
con solo las columnas que usan los hallazgos. Requiere duckdb (pip install duckdb).
"""
import time
from pathlib import Path

import duckdb

DATA = Path(__file__).resolve().parent.parent / "data"
CSV = DATA / "Data Zeia Prueba - 2026-04-01 al 2026-09-30.csv"
OUT = DATA / "base.parquet"

con = duckdb.connect()
t0 = time.time()
con.execute(f"""
COPY (
  SELECT
    (Fecha + Hora)::TIMESTAMP AS ts,
    Tablero AS tablero,
    "Punto de Medicion" AS punto,
    "Potencia activa total" AS p_kw,
    "Potencia reactiva total" AS q_kvar,
    "Consumo de energía activa hacia adelante" AS ea,
    "Consumo de energía reactiva hacia adelante" AS er
  FROM read_csv_auto('{CSV}')
) TO '{OUT}' (FORMAT PARQUET)
""")
print("parquet listo en", round(time.time() - t0, 1), "s ->", OUT)

n, tmin, tmax = duckdb.connect().execute(
    f"SELECT COUNT(*), MIN(ts), MAX(ts) FROM '{OUT}'"
).fetchone()
print("filas:", n, "rango:", tmin, "->", tmax)
