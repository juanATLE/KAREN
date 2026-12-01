# -*- coding: utf-8 -*-
"""A partir de data/base.parquet calcula:
- data/agg_mensual.parquet: kWh y kVArh por tablero/punto/mes (D1: diferencia
  del contador, ordenado por ts; D2: valida contra Potencia activa; outliers
  -> NULL).
- data/agg_horario.parquet: potencia promedio por hora, laborable vs findesemana.

Nota importante (ver specs/05-plan.md, pendientes): "Potencia activa total"
viene en **MW** para casi todos los puntos del CSV, salvo los tableros de
iluminacion (TD-A1..A4) y TD-FE que ya vienen en kW. Se confirmo comparando
el promedio de potencia contra la tasa de energia del contador Ea (deberian
coincidir via kWh_por_minuto ~= P_kw/60 segun D2); sin corregir esto, toda
cifra basada en P_kw queda ~1000x subestimada para esos puntos.
"""
from pathlib import Path

import duckdb

DATA = Path(__file__).resolve().parent.parent / "data"
BASE = str(DATA / "base.parquet")

KW_NATIVO = (
    "'Tablero TD-A1 (Alumbrado Primer Piso)',"
    "'Tablero TD-A2 (Alumbrado Segundo Piso)',"
    "'Tablero TD-A3 (Alumbrado  Tercer Piso)',"
    "'Tablero TD-A4 (Alumbrado Cuarto Piso)',"
    "'Tablero TD-FE'"
)

con = duckdb.connect()
con.execute(f"""
CREATE VIEW base AS
SELECT ts, tablero, punto, ea, er,
  p_kw * (CASE WHEN punto IN ({KW_NATIVO}) THEN 1.0 ELSE 1000.0 END) AS p_kw
FROM '{BASE}'
""")

# D1: energia por intervalo = diferencia del contador, ordenado por ts.
# Diferencias negativas (reinicio de contador) o > 3x el p99 del punto -> NULL.
con.execute("""
CREATE VIEW diffs AS
SELECT ts, tablero, punto, p_kw,
  ea - LAG(ea) OVER w AS d_ea,
  er - LAG(er) OVER w AS d_er
FROM base
WINDOW w AS (PARTITION BY tablero, punto ORDER BY ts)
""")

con.execute("""
CREATE VIEW p99 AS
SELECT tablero, punto,
  QUANTILE_CONT(d_ea, 0.99) FILTER (d_ea > 0) AS p99_ea,
  QUANTILE_CONT(d_er, 0.99) FILTER (d_er > 0) AS p99_er
FROM diffs GROUP BY tablero, punto
""")

con.execute("""
CREATE VIEW clean AS
SELECT d.ts, d.tablero, d.punto, d.p_kw,
  CASE WHEN d.d_ea IS NULL OR d.d_ea < 0 OR d.d_ea > 3 * p.p99_ea THEN NULL ELSE d.d_ea END AS d_ea,
  CASE WHEN d.d_er IS NULL OR d.d_er < 0 OR d.d_er > 3 * p.p99_er THEN NULL ELSE d.d_er END AS d_er
FROM diffs d JOIN p99 p USING (tablero, punto)
""")

print("== D2 validacion (correlacion kWh/min vs P_kw/60, por punto) ==")
for row in con.execute("""
    SELECT tablero, punto, ROUND(CORR(d_ea, p_kw/60.0), 3) AS corr
    FROM clean GROUP BY tablero, punto ORDER BY 1, 2
""").fetchall():
    print(row)

con.execute(f"""
COPY (
  SELECT tablero, punto, strftime(ts, '%Y-%m') AS mes,
    SUM(d_ea) AS kwh_mes, SUM(d_er) AS kvarh_mes
  FROM clean GROUP BY tablero, punto, mes
) TO '{DATA / "agg_mensual.parquet"}' (FORMAT PARQUET)
""")

con.execute(f"""
COPY (
  SELECT tablero, punto, EXTRACT(hour FROM ts) AS hora,
    (dayofweek(ts) IN (0, 6)) AS es_finde,
    AVG(p_kw) AS p_kw_prom
  FROM clean GROUP BY tablero, punto, hora, es_finde
) TO '{DATA / "agg_horario.parquet"}' (FORMAT PARQUET)
""")

print("\nlisto: data/agg_mensual.parquet, data/agg_horario.parquet")
