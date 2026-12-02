"""Paso 3 · Consumo: CSV de medidores -> base.parquet + ConsumoPreview,
y los agregados que usa el motor (mensual / horario).

La deteccion de unidad por medidor generaliza lo que se hizo a mano en
pipeline/03_aggregates.py: se compara la potencia promedio con la tasa del
contador de energia (kWh por minuto x 60 = kW). Razon ~1000 -> la potencia
viene en MW; ~1 -> en kW.
"""
import re
import unicodedata
from pathlib import Path

import duckdb


class ColumnasFaltantes(Exception):
    pass


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


# rol -> patrones por prioridad (sobre el nombre normalizado). El primero que
# calce con alguna columna gana; dentro de un patron, la primera columna.
SINONIMOS = {
    "fecha_hora": [r"^fecha hora$", r"^timestamp$", r"^datetime$", r"^fecha y hora$"],
    "fecha": [r"^fecha$", r"^date$", r"^dia$"],
    "hora": [r"^hora$", r"^time$"],
    "tablero": [r"^tablero$", r"^grupo$", r"^panel$", r"^board$"],
    "punto": [r"^punto de medicion$", r"^punto$", r"^medidor$", r"^circuito$", r"^meter$"],
    "potencia": [r"^potencia activa total$", r"^potencia activa$", r"^p kw$", r"^kw$", r"^active power"],
    "energia": [r"energia activa hacia adelante", r"energia activa importada", r"^energia activa$",
                r"^kwh$", r"^ea$", r"active energy"],
    "energia_reactiva": [r"energia reactiva hacia adelante", r"^energia reactiva$", r"^kvarh$", r"^er$"],
}
OBLIGATORIAS = ["tablero", "punto", "potencia", "energia"]
NOMBRE_ROL = {
    "fecha": "fecha", "hora": "hora", "fecha_hora": "fecha y hora", "tablero": "tablero",
    "punto": "punto de medición", "potencia": "potencia activa", "energia": "energía activa (contador)",
    "energia_reactiva": "energía reactiva (contador)",
}


def detectar_columnas(nombres: list[str]) -> dict[str, str]:
    norm = {c: _norm(c) for c in nombres}
    out: dict[str, str] = {}
    usadas: set[str] = set()
    for rol, patrones in SINONIMOS.items():
        for pat in patrones:
            col = next((c for c in nombres if c not in usadas and re.search(pat, norm[c])), None)
            if col:
                out[rol] = col
                usadas.add(col)
                break
    return out


def faltantes(cols: dict[str, str]) -> list[str]:
    falta = [r for r in OBLIGATORIAS if r not in cols]
    if "fecha_hora" not in cols and not ("fecha" in cols and "hora" in cols):
        falta.append("fecha_hora")
    return falta


def clasificar_unidad(razon: float | None) -> tuple[str, float]:
    """razon = kW segun contador / potencia reportada."""
    if razon is None or razon <= 0:
        return "desconocida", 1.0
    if 300 <= razon <= 3000:
        return "MW", 1000.0
    if 0.3 <= razon <= 3:
        return "kW", 1.0
    return "desconocida", 1.0


def _q(col: str) -> str:
    return '"' + col.replace('"', '""') + '"'


def ingerir(csv_path: Path, destino: Path) -> dict:
    """CSV -> destino/base.parquet. Devuelve ConsumoPreview."""
    con = duckdb.connect()
    src = f"read_csv_auto('{csv_path.as_posix()}', sample_size=20000)"
    nombres = [r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {src}").fetchall()]
    cols = detectar_columnas(nombres)
    falta = faltantes(cols)
    if falta:
        raise ColumnasFaltantes(
            "No encontramos estas columnas en el CSV: " + ", ".join(NOMBRE_ROL[f] for f in falta)
            + ". Columnas del archivo: " + ", ".join(nombres))

    if "fecha_hora" in cols:
        ts = f"CAST({_q(cols['fecha_hora'])} AS TIMESTAMP)"
    else:
        ts = f"CAST(CAST({_q(cols['fecha'])} AS VARCHAR) || ' ' || CAST({_q(cols['hora'])} AS VARCHAR) AS TIMESTAMP)"
    er = f"CAST({_q(cols['energia_reactiva'])} AS DOUBLE)" if "energia_reactiva" in cols else "NULL::DOUBLE"
    base = destino / "base.parquet"
    con.execute(f"""
        COPY (
          SELECT {ts} AS ts,
            CAST({_q(cols['tablero'])} AS VARCHAR) AS tablero,
            CAST({_q(cols['punto'])} AS VARCHAR) AS punto,
            CAST({_q(cols['potencia'])} AS DOUBLE) AS p_raw,
            CAST({_q(cols['energia'])} AS DOUBLE) AS ea,
            {er} AS er
          FROM {src}
        ) TO '{base.as_posix()}' (FORMAT PARQUET)
    """)

    filas, desde, hasta = con.execute(f"SELECT COUNT(*), MIN(ts), MAX(ts) FROM '{base.as_posix()}'").fetchone()
    # Intervalo tipico entre lecturas (minutos) y razon contador/potencia por medidor.
    # Los saltos del contador (reinicios, hasta 1e5 kWh en un minuto) se
    # descartan con el mismo criterio que la limpieza: > 3x el p99 del medidor.
    medidores = con.execute(f"""
        WITH d AS (
          SELECT tablero, punto, p_raw,
            ea - LAG(ea) OVER w AS d_ea,
            date_diff('second', LAG(ts) OVER w, ts) / 60.0 AS d_min
          FROM '{base.as_posix()}'
          WINDOW w AS (PARTITION BY tablero, punto ORDER BY ts)
        ), p AS (
          SELECT tablero, punto, QUANTILE_CONT(d_ea, 0.99) FILTER (d_ea > 0) AS p99 FROM d GROUP BY 1, 2
        ), v AS (
          SELECT d.*, (d.d_ea >= 0 AND d.d_ea <= 3 * COALESCE(p.p99, 0) AND d.d_min > 0 AND d.d_min <= 60) AS ok
          FROM d JOIN p USING (tablero, punto)
        )
        SELECT tablero, punto, COUNT(*) AS filas,
          AVG(d_ea * 60.0 / d_min) FILTER (ok) AS kw_contador,
          AVG(p_raw) FILTER (ok) AS p_prom,
          MEDIAN(d_min) AS intervalo_min
        FROM v GROUP BY tablero, punto ORDER BY tablero, punto
    """).fetchall()

    lista, avisos, intervalos = [], [], []
    for tablero, punto, n, kw_cont, p_prom, intervalo in medidores:
        razon = (kw_cont / p_prom) if (kw_cont and p_prom and p_prom > 0) else None
        unidad, factor = clasificar_unidad(razon)
        if unidad == "desconocida":
            avisos.append(f"No pudimos saber la unidad de «{punto}» (¿medidor apagado?): se asume kW.")
        if intervalo:
            intervalos.append(intervalo)
        lista.append({"tablero": tablero, "punto": punto, "filas": int(n),
                      "factor_kw": factor, "unidad_detectada": unidad})
    if "energia_reactiva" not in cols:
        avisos.append("El CSV no trae energía reactiva: no se podrá repartir el cargo de reactiva por área.")

    return {
        "filas": int(filas),
        "desde": str(desde),
        "hasta": str(hasta),
        "columnas": cols,
        "medidores": lista,
        "avisos": avisos,
        "intervalo_min": round(sorted(intervalos)[len(intervalos) // 2], 3) if intervalos else 1.0,
    }


# ----------------------------------------------------------------------------
# Agregados para el motor
# ----------------------------------------------------------------------------

def preparar(con: duckdb.DuckDBPyConnection, base: Path, factores: dict[tuple[str, str], float]) -> None:
    """Crea las vistas `base` (potencia en kW) y `clean` (deltas de contador
    sin reinicios ni saltos), con la misma limpieza que pipeline/03_aggregates.py."""
    con.execute("CREATE OR REPLACE TEMP TABLE factores (tablero VARCHAR, punto VARCHAR, f DOUBLE)")
    if factores:
        con.executemany("INSERT INTO factores VALUES (?, ?, ?)",
                        [(t, p, f) for (t, p), f in factores.items()])
    con.execute(f"""
        CREATE OR REPLACE TEMP VIEW base AS
        SELECT b.ts, b.tablero, b.punto, b.ea, b.er, b.p_raw * COALESCE(f.f, 1.0) AS p_kw
        FROM '{base.as_posix()}' b LEFT JOIN factores f USING (tablero, punto)
    """)
    con.execute("""
        CREATE OR REPLACE TEMP VIEW diffs AS
        SELECT ts, tablero, punto, p_kw,
          ea - LAG(ea) OVER w AS d_ea, er - LAG(er) OVER w AS d_er
        FROM base WINDOW w AS (PARTITION BY tablero, punto ORDER BY ts)
    """)
    con.execute("""
        CREATE OR REPLACE TEMP VIEW p99 AS
        SELECT tablero, punto,
          QUANTILE_CONT(d_ea, 0.99) FILTER (d_ea > 0) AS p99_ea,
          QUANTILE_CONT(d_er, 0.99) FILTER (d_er > 0) AS p99_er
        FROM diffs GROUP BY tablero, punto
    """)
    con.execute("""
        CREATE OR REPLACE TEMP VIEW clean AS
        SELECT d.ts, d.tablero, d.punto, d.p_kw,
          CASE WHEN d.d_ea IS NULL OR d.d_ea < 0 OR d.d_ea > 3 * p.p99_ea THEN NULL ELSE d.d_ea END AS d_ea,
          CASE WHEN d.d_er IS NULL OR d.d_er < 0 OR d.d_er > 3 * p.p99_er THEN NULL ELSE d.d_er END AS d_er
        FROM diffs d JOIN p99 p USING (tablero, punto)
    """)
    con.execute("""
        CREATE OR REPLACE TEMP TABLE agg_mensual AS
        SELECT tablero, punto, strftime(ts, '%Y-%m') AS mes,
          SUM(d_ea) AS kwh_mes, SUM(d_er) AS kvarh_mes
        FROM clean GROUP BY tablero, punto, mes
    """)
    con.execute("""
        CREATE OR REPLACE TEMP TABLE agg_horario AS
        SELECT tablero, punto, CAST(EXTRACT(hour FROM ts) AS INTEGER) AS hora,
          (dayofweek(ts) IN (0, 6)) AS es_finde, AVG(p_kw) AS p_kw_prom
        FROM clean GROUP BY tablero, punto, hora, es_finde
    """)
