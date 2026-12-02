"""Paso 5 · Analisis generico: mismos H1-H5 que pipeline/04_hallazgos.py, pero
por categoria del mapa (no por nombre de tablero), y las demas salidas del
contrato (resumen, unifilar, perfiles, recibos).

Un hallazgo sin los datos que necesita no se genera: se anota en `avisos`.
"""
import math
import statistics

import duckdb

from . import mapa as M

MES_CORTO = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"]
MES_LARGO = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
             "setiembre", "octubre", "noviembre", "diciembre"]
CAT_NOMBRE = {
    "climatizacion": "Aire acondicionado", "iluminacion": "Iluminación", "emergencia": "Emergencia",
    "agua": "Bombas de agua", "ventilacion": "Ventilación", "tomacorrientes": "Tomacorrientes",
    None: "Otros",
}
REDUCCION_PICO = {"climatizacion": 0.25, "iluminacion": 0.10}  # igual que pipeline/04 (H1)
LINEA_BASE_NOCHE = 0.30  # igual que pipeline/04 (H3)


def mes_largo(m: str) -> str:
    return MES_LARGO[int(m[5:7]) - 1]


def periodo(meses: list[str]) -> str:
    a, b = meses[0], meses[-1]
    if a[:4] == b[:4]:
        return f"{MES_CORTO[int(a[5:7]) - 1]}–{MES_CORTO[int(b[5:7]) - 1]} {b[:4]}"
    return f"{MES_CORTO[int(a[5:7]) - 1]} {a[:4]}–{MES_CORTO[int(b[5:7]) - 1]} {b[:4]}"


def fecha_iso(fecha: str) -> str:
    d, hm = fecha.split(" ")
    dd, mm, yyyy = d.split("/")
    return f"{yyyy}-{mm.zfill(2)}-{dd.zfill(2)} {hm}"


def _r(x, n=1):
    return None if x is None else round(x, n)


class Analisis:
    def __init__(self, con: duckdb.DuckDBPyConnection, config: dict, recibos: list[dict],
                 nodos: list[dict], intervalo_min: float = 1.0):
        self.con = con
        self.cfg = config
        self.tc = float(config["tc"])
        self.rec = sorted(recibos, key=lambda c: c["mes"])
        self.meses = [c["mes"] for c in self.rec]
        self.nodos = nodos
        self.por_id = {n["id"]: n for n in nodos}
        self.top = M.medidores_alto_nivel(nodos)          # totales sin doble conteo
        self.por_cat = M.medidores_por_categoria(nodos)   # analisis por categoria
        self.intervalo = intervalo_min
        self.avisos: list[str] = []

    # ------------------------------------------------------------------ util
    def _top_cat(self, cat):
        return [n for n in self.por_cat if n["categoria"] == cat]

    def _cats_top(self):
        return list(dict.fromkeys(n["categoria"] for n in self.por_cat))

    # ------------------------------------------------------------------ H1
    def h1_pico(self):
        meses, por_cat, red, costo = [], {}, [], []
        cats = self._cats_top()
        for c in self.rec:
            if not c.get("demanda_coincidente_fecha") or not c.get("costo_potencia_soles_kw"):
                continue
            ts = fecha_iso(c["demanda_coincidente_fecha"])
            filas = self.con.execute("""
                SELECT tablero, punto, AVG(p_kw) FROM base
                WHERE ts BETWEEN ?::TIMESTAMP - INTERVAL 15 MINUTE AND ?::TIMESTAMP + INTERVAL 15 MINUTE
                GROUP BY 1, 2""", [ts, ts]).fetchall()
            kw = {(t, p): v for t, p, v in filas}
            valores = {cat: sum(kw.get((n["tablero"], n["punto"])) or 0.0 for n in self._top_cat(cat)) for cat in cats}
            if not any(valores.values()):
                continue
            meses.append(c["mes"])
            for cat in cats:
                por_cat.setdefault(cat, []).append(valores[cat])
            red.append(sum(REDUCCION_PICO.get(cat, 0) * valores[cat] for cat in cats))
            costo.append(c["costo_potencia_soles_kw"])
        if not meses:
            self.avisos.append("Pico de 7 pm: faltan la fecha del pico o el costo por kW en los recibos.")
            return None
        if not any(red):
            self.avisos.append("Pico de 7 pm: no hay aire acondicionado ni iluminación medidos para reducir.")
            return None
        ahorro = sum(r * k for r, k in zip(red, costo)) / len(meses) * 12
        totales = [sum(por_cat[cat][i] for cat in cats) for i in range(len(meses))]
        cats_orden = sorted(cats, key=lambda c: -sum(por_cat[c]))
        mayor = cats_orden[0]
        pct_mayor = 100 * sum(por_cat[mayor]) / sum(totales) if sum(totales) else 0
        hay_aa = "climatizacion" in cats
        return {
            "id": "H1", "titulo": "Lo que pagas por el pico de las 7 pm", "tipo": "ahorro",
            "categoria": "pico_19h", "severidad": "alta",
            "ahorro_anual_soles": {"min": round(ahorro * 0.8, -2), "max": round(ahorro * 1.2, -2)},
            "inversion_soles": {"min": 0, "max": 3000}, "retorno_meses": 1,
            "explicacion_simple": (
                "Cada mes te cobran un cargo según cuánta potencia pides justo en el momento más caro "
                f"del sistema (el 'pico de las 7 pm'). {CAT_NOMBRE[mayor]} representa el "
                f"{pct_mayor:.0f}% de ese pico."),
            "accion": {
                "que": ("Pre-enfriar la tienda antes de las 6 pm y bajar la carga del aire acondicionado "
                        "entre 6:45 y 7:15 pm; apagar iluminación no esencial en ese mismo rango.")
                if hay_aa else "Apagar iluminación no esencial entre 6:45 y 7:15 pm.",
                "responsable": "Jefe de mantenimiento", "plazo": "esta semana",
            },
            "evidencia": {
                "tipo_grafico": "barras", "titulo": "Potencia en el momento del pico, por área (kW)",
                "eje_x": meses, "unidad": "kW",
                "series": [{"nombre": CAT_NOMBRE[c], "valores": [_r(v) for v in por_cat[c]]} for c in cats_orden],
                "resaltar": [meses[-1]],
            },
            "tableros": [n["id"] for c in REDUCCION_PICO for n in self._top_cat(c)],
            "confianza": "media",
            "supuestos": [
                f"Tipo de cambio {self.tc}",
                "Reducción factible: 25% en aire acondicionado, 10% en iluminación",
                "Costo por kW-mes en hora punta tomado de cada recibo",
                "Potencia medida en ventana de ±15 min alrededor del pico que reporta cada recibo",
            ],
        }

    # ------------------------------------------------------------------ H2
    def h2_reactiva(self):
        serie = [c.get("reactiva_exceso_soles") for c in self.rec]
        validos = [s for s in serie if s is not None]
        if not validos or sum(validos) <= 0:
            self.avisos.append("Reactiva: los recibos no tienen cargo por energía reactiva.")
            return None
        n_meses = len(validos)
        ahorro = sum(validos) * 12 / n_meses
        exceso_cat, fp_cat = {}, {}
        for n in self.por_cat:
            filas = self.con.execute(
                "SELECT kwh_mes, kvarh_mes FROM agg_mensual WHERE tablero=? AND punto=? AND kvarh_mes IS NOT NULL",
                [n["tablero"], n["punto"]]).fetchall()
            for kwh, kvarh in filas:
                if not kwh:
                    continue
                exceso_cat[n["categoria"]] = exceso_cat.get(n["categoria"], 0) + max(0.0, kvarh - 0.30 * kwh)
                fp_cat.setdefault(n["categoria"], []).append(kwh / math.sqrt(kwh ** 2 + kvarh ** 2))
        frase, supuestos_fp, tableros = "", [], []
        total_exc = sum(exceso_cat.values())
        if total_exc > 0:
            mayor = max(exceso_cat, key=exceso_cat.get)
            pct = 100 * exceso_cat[mayor] / total_exc
            frase = f" {'Casi todo' if pct >= 80 else 'La mayor parte'} ({pct:.0f}%) viene de {CAT_NOMBRE[mayor].lower()}."
            tableros = [n["id"] for n in self._top_cat(mayor)]
            supuestos_fp = ["Factor de potencia por área (CSV): " + ", ".join(
                f"{CAT_NOMBRE[c].lower()} {statistics.mean(v):.2f}" for c, v in fp_cat.items())]
        return {
            "id": "H2", "titulo": "Cargo por mal uso de energía (reactiva)", "tipo": "ahorro",
            "categoria": "reactiva", "severidad": "media",
            "ahorro_anual_soles": {"min": round(ahorro * 0.9, -2), "max": round(ahorro * 1.1, -2)},
            "inversion_soles": {"min": 1500, "max": 5000},
            "retorno_meses": round(1500 / (ahorro / 12), 1) if ahorro else None,
            "explicacion_simple": (
                "Los motores grandes desperdician parte de la energía que reciben, como la espuma en un vaso "
                "de cerveza; la distribuidora te cobra esa espuma cada mes." + frase),
            "accion": {
                "que": "Revisar el banco de condensadores (que esté operativo y bien calibrado) o instalar uno; "
                       "el objetivo es un factor de potencia mayor a 0.96.",
                "responsable": "Jefe de mantenimiento", "plazo": "este mes",
            },
            "evidencia": {
                "tipo_grafico": "barras", "titulo": "Cargo por mal uso de energía (S/)",
                "eje_x": self.meses, "unidad": "S/", "series": [{"nombre": "Cargo", "valores": serie}],
            },
            "tableros": tableros, "confianza": "alta",
            "supuestos": [
                "Monto mensual: dato real del recibo (exceso de energía reactiva)",
                f"Anualizado sobre los {n_meses} meses observados",
                *supuestos_fp,
                "Inversión estimada para revisar o reparar un banco existente, no reemplazo completo",
            ],
        }

    # ------------------------------------------------------------------ H3
    def h3_noche(self):
        luz = self._top_cat("iluminacion")
        if not luz:
            self.avisos.append("Tienda cerrada: no hay tableros de iluminación en el mapa.")
            return None
        cierre = int(self.cfg["horario_cierre"][:2])
        apertura = int(self.cfg["horario_apertura"][:2])
        ini, fin = (cierre + 1) % 24, (apertura - 2) % 24
        if ini == fin:
            self.avisos.append("Tienda cerrada: el horario no deja una ventana nocturna.")
            return None
        cond = (f"(EXTRACT(hour FROM ts) >= {ini} OR EXTRACT(hour FROM ts) < {fin})" if ini > fin
                else f"(EXTRACT(hour FROM ts) >= {ini} AND EXTRACT(hour FROM ts) < {fin})")
        filtro = " OR ".join("(tablero = ? AND punto = ?)" for _ in luz)
        params = [x for n in luz for x in (n["tablero"], n["punto"])]
        filas = self.con.execute(f"""
            SELECT strftime(ts, '%Y-%m') AS mes, SUM(p_kw) * {self.intervalo} / 60.0,
              SUM(p_kw) FILTER ({cond}) * {self.intervalo} / 60.0
            FROM base WHERE {filtro} GROUP BY mes ORDER BY mes""", params).fetchall()
        datos = {m: (t, n) for m, t, n in filas if m in self.meses and t}
        meses = [m for m in self.meses if m in datos]
        if not meses:
            self.avisos.append("Tienda cerrada: el CSV no cubre los meses de los recibos.")
            return None
        precios = [c["precio_energia_usd_mwh"] for c in self.rec if c.get("precio_energia_usd_mwh")]
        if precios:
            soles_kwh = statistics.mean(precios) * self.tc / 1000
        else:
            soles_kwh = statistics.mean(c["total_soles"] / (c["energia_total_mwh"] * 1000) for c in self.rec)
        exceso = [(datos[m][1] or 0) * (1 - LINEA_BASE_NOCHE) for m in meses]
        ahorro = sum(exceso) * soles_kwh * 12 / len(meses)
        pct = [100 * (datos[m][1] or 0) / datos[m][0] for m in meses]
        return {
            "id": "H3", "titulo": "Consumo con la tienda cerrada", "tipo": "ahorro",
            "categoria": "tienda_cerrada", "severidad": "media",
            "ahorro_anual_soles": {"min": round(ahorro * 0.7, -2), "max": round(ahorro * 1.3, -2)},
            "inversion_soles": {"min": 0, "max": 1500}, "retorno_meses": 1,
            "explicacion_simple": (
                f"Entre las {ini}:00 y las {fin}:00, con la tienda cerrada, la iluminación sigue usando entre "
                f"{min(pct):.0f}% y {max(pct):.0f}% de su consumo del mes."),
            "accion": {
                "que": "Instalar temporizadores para apagar iluminación no esencial fuera del horario de atención.",
                "responsable": "Gerente de tienda", "plazo": "esta semana",
            },
            "evidencia": {
                "tipo_grafico": "linea",
                "titulo": f"Consumo nocturno ({ini}:00–{fin}:00) como % del consumo del mes",
                "eje_x": meses, "unidad": "%",
                "series": [{"nombre": "Iluminación", "valores": [round(p, 1) for p in pct]}],
            },
            "tableros": [n["id"] for n in luz], "confianza": "baja",
            "supuestos": [
                f"Horario de atención {self.cfg['horario_apertura']}–{self.cfg['horario_cierre']}; ventana "
                f"nocturna {ini}:00–{fin}:00",
                "Línea base razonable: 30% del consumo nocturno actual (seguridad/mínimo indispensable)",
                "Precio de energía promedio de los meses observados",
            ],
        }

    # ------------------------------------------------------------------ H4
    def h4_contratada(self):
        filas = [(c["mes"], c["demanda_max_hfp_kw"], c["potencia_contratada_hfp_kw"]) for c in self.rec
                 if c.get("demanda_max_hfp_kw") and c.get("potencia_contratada_hfp_kw")]
        if not filas:
            self.avisos.append("Potencia contratada: los recibos no traen demanda máxima y potencia contratada.")
            return None
        meses = [f[0] for f in filas]
        margenes = [1 - d / k for _, d, k in filas]
        i = margenes.index(min(margenes))
        mes, dem, con = filas[i]
        return {
            "id": "H4", "titulo": "Estás al límite de tu potencia contratada" if margenes[i] < 0.1
            else "Tu potencia contratada tiene margen", "tipo": "riesgo",
            "categoria": "potencia_contratada", "severidad": "alta" if margenes[i] < 0.03 else
            ("media" if margenes[i] < 0.1 else "baja"),
            "ahorro_anual_soles": None, "inversion_soles": None, "retorno_meses": None,
            "explicacion_simple": (
                f"En {mes_largo(mes)} llegaste a {dem:.0f} de los {con:.0f} kW que tienes contratados "
                f"(margen de {margenes[i] * 100:.1f}%)." + (" Si te pasas, te multan." if margenes[i] < 0.1 else "")),
            "accion": {
                "que": "Evitar encender todos los equipos grandes a la vez y revisar el contrato de potencia.",
                "responsable": "Gerente de operaciones", "plazo": "este mes",
            },
            "evidencia": {
                "tipo_grafico": "barras", "titulo": "Demanda máxima vs contratada (kW)", "eje_x": meses, "unidad": "kW",
                "series": [{"nombre": "Demanda máxima", "valores": [f[1] for f in filas]},
                           {"nombre": "Contratada", "valores": [f[2] for f in filas]}],
                "resaltar": [mes],
            },
            "tableros": [n["id"] for n in self.top], "confianza": "alta",
            "supuestos": ["Datos del recibo (demanda máxima y potencia contratada)"],
        }

    # ------------------------------------------------------------------ H5
    def h5_precio(self):
        filas = [(c["mes"], c["precio_energia_usd_mwh"], c["energia_total_mwh"]) for c in self.rec
                 if c.get("precio_energia_usd_mwh")]
        if len(filas) < 2:
            self.avisos.append("Precio de la energía: se necesitan al menos 2 recibos con precio.")
            return None
        meses = [f[0] for f in filas]
        precios = [f[1] for f in filas]
        var_precio = precios[-1] / precios[0]
        if 0.87 < var_precio < 1.15:
            self.avisos.append("Precio de la energía: estable en el periodo, no se reporta como hallazgo.")
            return None
        var_consumo = (filas[-1][2] - filas[0][2]) / filas[0][2] * 100
        saltos = [precios[i] - precios[i - 1] for i in range(1, len(precios))]
        j = max(range(len(saltos)), key=lambda k: abs(saltos[k])) + 1
        subio = var_precio > 1
        proveedor = self.cfg.get("proveedor") or "tu proveedor"
        return {
            "id": "H5", "titulo": "El precio de tu energía subió fuerte" if subio else "El precio de tu energía bajó",
            "tipo": "contexto", "categoria": "precio_energia", "severidad": "media" if subio else "baja",
            "ahorro_anual_soles": None, "inversion_soles": None, "retorno_meses": None,
            "explicacion_simple": (
                f"Entre {mes_largo(meses[0])} y {mes_largo(meses[-1])} consumiste {abs(var_consumo):.0f}% "
                f"{'menos' if var_consumo < 0 else 'más'}, pero cada unidad de energía te costó "
                + (f"{var_precio:.1f} veces más. Tu recibo no subió por tu tienda, subió por el mercado."
                   if subio else f"{(1 - var_precio) * 100:.0f}% menos.")),
            "accion": {
                "que": f"Revisar con {proveedor} cómo se fija el precio de tu contrato de energía.",
                "responsable": "Gerente de finanzas", "plazo": "próxima renovación",
            },
            "evidencia": {
                "tipo_grafico": "linea", "titulo": "Precio de la energía (US$/MWh)", "eje_x": meses,
                "unidad": "US$/MWh", "series": [{"nombre": "Precio", "valores": precios}], "resaltar": [meses[j]],
            },
            "tableros": [], "confianza": "alta", "supuestos": ["Datos del recibo"],
        }

    def hallazgos(self) -> list[dict]:
        out = []
        for f in (self.h1_pico, self.h2_reactiva, self.h3_noche, self.h4_contratada, self.h5_precio):
            h = f()
            if h:
                out.append(h)
        return out

    # ------------------------------------------------------------------ resumen
    def resumen(self, hallazgos: list[dict]) -> dict:
        totales = [c["total_soles"] for c in self.rec]
        var = (totales[-1] - totales[0]) / totales[0] * 100 if len(totales) > 1 else 0.0
        energia = [c["energia_total_mwh"] for c in self.rec]
        var_e = (energia[-1] - energia[0]) / energia[0] * 100 if len(energia) > 1 else 0.0
        ahorro_h = [h for h in hallazgos if h["tipo"] == "ahorro" and h["ahorro_anual_soles"]]
        if var >= 80:
            frase = "casi se duplicó"
        elif var >= 20:
            frase = f"subió {var:.0f}%"
        elif var <= -10:
            frase = f"bajó {abs(var):.0f}%"
        else:
            frase = "se mantuvo estable"
        aunque = " aunque consumes menos" if var > 20 and var_e < 0 else ""
        return {
            "mock": False, "tienda": self.cfg["nombre"], "periodo": periodo(self.meses),
            "ahorro_anual_soles": {
                "min": round(sum(h["ahorro_anual_soles"]["min"] for h in ahorro_h), -2),
                "max": round(sum(h["ahorro_anual_soles"]["max"] for h in ahorro_h), -2)},
            "gasto_mensual_promedio_soles": round(statistics.mean(totales), 2),
            "variacion_gasto_pct": round(var, 1),
            "mensaje_principal": (
                f"Tu recibo {frase} desde {mes_largo(self.meses[0])}{aunque}. "
                f"Hay {len(ahorro_h)} cosas que puedes corregir." if len(totales) > 1
                else f"Hay {len(ahorro_h)} cosas que puedes corregir."),
            "top_hallazgos": [h["id"] for h in sorted(
                ahorro_h, key=lambda h: h["ahorro_anual_soles"]["max"], reverse=True)[:3]],
        }

    # ------------------------------------------------------------------ recibos
    def recibos_api(self) -> dict:
        meses = []
        for c in self.rec:
            precio = c.get("precio_energia_usd_mwh")
            if not precio:
                precio = c["total_soles"] / self.tc / c["energia_total_mwh"]
                self.avisos.append(f"Recibo {c['mes']}: sin precio de energía, se muestra el precio total promedio.")
            fila = {"mes": c["mes"], "energia_mwh": c["energia_total_mwh"],
                    "precio_energia_usd_mwh": round(precio, 2), "total_soles": c["total_soles"]}
            for k_api, k in [("demanda_coincidente_kw", "demanda_coincidente_kw"),
                             ("demanda_max_hfp_kw", "demanda_max_hfp_kw"),
                             ("potencia_contratada_kw", "potencia_contratada_hfp_kw"),
                             ("reactiva_exceso_soles", "reactiva_exceso_soles")]:
                if c.get(k) is not None:
                    fila[k_api] = c[k]
            meses.append(fila)
        return {"mock": False, "tc_supuesto": self.tc, "meses": meses}

    def recibos_detalle(self) -> dict:
        """ReciboDetalle por mes, desglosado con los campos disponibles."""
        out = {}
        for c in self.rec:
            cargos = []
            if c.get("precio_energia_usd_mwh"):
                cargos.append(("Energía activa", "La energía que consumiste",
                               c["energia_total_mwh"] * c["precio_energia_usd_mwh"] * self.tc, True))
            if c.get("demanda_coincidente_kw") and c.get("costo_potencia_soles_kw"):
                cargos.append(("Potencia en hora punta", "Pago por tu consumo en el pico de 7 pm",
                               c["demanda_coincidente_kw"] * c["costo_potencia_soles_kw"], True))
            if c.get("reactiva_exceso_soles"):
                cargos.append(("Energía reactiva", "Cargo por mal uso de energía", c["reactiva_exceso_soles"], True))
            resto = c["total_soles"] - sum(x[2] for x in cargos)
            if resto > 0:
                cargos.append(("Otros cargos", "Peajes, cargos de ley e impuestos", resto, False))
            out[c["mes"]] = {
                "mock": False, "mes": c["mes"], "total_soles": c["total_soles"],
                "cargos": [{"concepto": a, "concepto_simple": b, "monto_soles": round(m, 2),
                            "controlable": k, "asignacion": []} for a, b, m, k in cargos],
            }
        return out

    # ------------------------------------------------------------------ unifilar + perfiles
    def _puntos_de(self, nid: str) -> list[tuple[str, str]]:
        n = self.por_id[nid]
        if M.medido(n):
            return [(n["tablero"], n["punto"])]
        return [(m["tablero"], m["punto"]) for m in M.medidores_alto_nivel(self.nodos, desde=nid)]

    def _kwh_prom(self, puntos) -> float:
        if not puntos:
            return 0.0
        filtro = " OR ".join("(tablero = ? AND punto = ?)" for _ in puntos)
        params = [x for p in puntos for x in p]
        v = self.con.execute(f"""
            SELECT AVG(kwh) FROM (SELECT mes, SUM(kwh_mes) AS kwh FROM agg_mensual
              WHERE ({filtro}) AND mes IN (SELECT UNNEST(?::VARCHAR[])) GROUP BY mes)""",
            params + [self.meses]).fetchone()[0]
        return float(v or 0.0)

    def unifilar(self, hallazgos: list[dict]) -> dict:
        kwh_total = statistics.mean(c["energia_total_mwh"] for c in self.rec) * 1000
        tarifa = statistics.mean(c["total_soles"] for c in self.rec) / kwh_total
        total_soles = round(kwh_total * tarifa)

        h = M.hijos(self.nodos)
        raiz = h[None][0]
        kwh = {n["id"]: self._kwh_prom(self._puntos_de(n["id"])) for n in self.nodos}
        kwh[raiz] = kwh_total
        nodos = list(self.nodos)
        medido_total = sum(kwh[c] for c in h.get(raiz, []))
        if kwh_total - medido_total > 0.01 * kwh_total:
            nodos.append({"id": "NO-MEDIDO", "nombre": "Consumo no medido (resto de la tienda sin medidor)",
                          "nombre_simple": "Sin medidor", "tipo": "carga", "padre": raiz,
                          "categoria": "no_medido", "tablero": None, "punto": None})
            kwh["NO-MEDIDO"] = kwh_total - medido_total
        h = M.hijos(nodos)
        niveles = M.niveles(nodos)
        niveles["NO-MEDIDO"] = 3

        sev = {}
        rango = {"alta": 3, "media": 2, "baja": 1}
        for hz in hallazgos:
            for tid in hz["tableros"]:
                if rango[hz["severidad"]] > rango.get(sev.get(tid), 0):
                    sev[tid] = hz["severidad"]

        salida, n_alertas = [], 0
        for n in nodos:
            nid = n["id"]
            tiene_medidor = M.medido(n)
            s = sev.get(nid)
            estado = "rojo" if s == "alta" else "amarillo" if s == "media" else ("verde" if tiene_medidor else "gris")
            n_alertas += estado in ("rojo", "amarillo")
            suma_hijos = sum(kwh.get(c, 0) for c in h.get(nid, []))
            soles = round(kwh[nid] * tarifa)
            salida.append({
                "id": nid, "nombre": n["nombre"], "nombre_simple": n["nombre_simple"],
                "tipo": n["tipo"], "padre": n["padre"], "x": 0, "y": 0, "estado": estado,
                "tiene_medidor": tiene_medidor, "capacidad": None, "consumo_mes_soles": soles,
                "hallazgos": [hz["id"] for hz in hallazgos if nid in hz["tableros"]],
                "nivel": niveles.get(nid, 3), "categoria": n["categoria"],
                "consumo_mes_kwh": round(kwh[nid], 1),
                "pct_total": round(soles / total_soles * 100, 1) if total_soles else 0,
                "en_revision": bool(tiene_medidor and kwh[nid] and suma_hijos > kwh[nid] * 1.01),
            })
        return {"mock": False, "imagen_url": "", "ancho": 0, "alto": 0, "total_mes_soles": total_soles,
                "n_alertas": n_alertas, "nodos": salida}

    def perfiles(self) -> dict:
        kwh_total = statistics.mean(c["energia_total_mwh"] for c in self.rec) * 1000
        tarifa = statistics.mean(c["total_soles"] for c in self.rec) / kwh_total
        out = {}
        for n in self.nodos:
            puntos = self._puntos_de(n["id"])
            if not puntos:
                continue
            filtro = " OR ".join("(tablero = ? AND punto = ?)" for _ in puntos)
            params = [x for p in puntos for x in p]
            filas = self.con.execute(
                f"SELECT hora, es_finde, SUM(p_kw_prom) FROM agg_horario WHERE {filtro} GROUP BY 1, 2",
                params).fetchall()
            lab = {hh: v for hh, f, v in filas if not f}
            fds = {hh: v for hh, f, v in filas if f}
            mens = self.con.execute(
                f"SELECT mes, SUM(kwh_mes) FROM agg_mensual WHERE {filtro} GROUP BY 1 ORDER BY 1", params).fetchall()
            horas = list(range(24))
            out[n["id"]] = {
                "mock": False, "tablero_id": n["id"],
                "perfil_24h": {
                    "horas": horas,
                    "laborable": [round(max(0.0, lab.get(x) or 0.0), 1) for x in horas],
                    "fin_de_semana": [round(max(0.0, fds.get(x) or 0.0), 1) for x in horas],
                },
                "mensual": {"meses": [m for m, _ in mens], "kwh": [round(k or 0.0, 1) for _, k in mens],
                            "soles": [round((k or 0.0) * tarifa) for _, k in mens]},
            }
        return out
