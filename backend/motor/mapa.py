"""Paso 4 · Mapa de la tienda: propuesta desde el CSV, validacion y utilidades
de arbol que usa el motor (nodos efectivos, niveles, medidores de nivel alto).
"""
import json
import logging
import re
import unicodedata

logger = logging.getLogger("karen.mapa")

RAIZ_ID = "ENTRADA"

# Palabras clave -> categoria (sobre nombre normalizado; primera que calce gana).
REGLAS_CATEGORIA = [
    (r"emergencia|\btge\b|tge ", "emergencia"),
    (r"alumbrado|ilumina|luminaria|\bluz\b|\btd a\d", "iluminacion"),
    (r"chiller|hvac|\buma|\bumas\b|aire acondicionado|\baa\b|clima|\bfan ?coil|\bvrf\b|condensador(a)? de aire", "climatizacion"),
    (r"bomba|\bbah[ps]?\b|agua", "agua"),
    (r"\bvm\b|ventil|extractor|inyector", "ventilacion"),
    (r"tomacorriente|\btc\b|fuerza", "tomacorrientes"),
]

NOMBRE_SIMPLE_REGLAS = [
    (r"chiller\s*(\d+)", "Enfriador {0}"),
    (r"umas?\s*(\d+)", "Manejadora de aire {0}"),
    (r"alumbrado\s+(primer|segundo|tercer|cuarto|quinto)\s+piso", "Iluminación — {0} piso"),
]


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def categoria_sugerida(*textos: str) -> str | None:
    for texto in textos:
        t = _norm(texto)
        for patron, cat in REGLAS_CATEGORIA:
            if re.search(patron, t):
                return cat
    return None


def nombre_simple_sugerido(punto: str) -> str:
    t = _norm(punto)
    for patron, plantilla in NOMBRE_SIMPLE_REGLAS:
        m = re.search(patron, t)
        if m:
            return plantilla.format(*(g.capitalize() for g in m.groups()))
    return punto.strip()


def _id(texto: str, usados: set[str]) -> str:
    base = re.sub(r"[^A-Za-z0-9]+", "-", unicodedata.normalize("NFKD", texto)
                  .encode("ascii", "ignore").decode()).strip("-").upper()[:40] or "NODO"
    cand, n = base, 2
    while cand in usados:
        cand, n = f"{base}-{n}", n + 1
    usados.add(cand)
    return cand


def _es_general(punto: str, tablero: str) -> bool:
    p, t = _norm(punto), _norm(tablero)
    return bool(re.search(r"\bgeneral\b|\bllave general\b|\bprincipal\b", p)) or p == t or (len(p) > 3 and p in t)


def proponer(medidores: list[dict]) -> dict:
    """Arbol inicial: raiz virtual -> por tablero del CSV, su punto 'general'
    (o un agrupador sin medidor) -> el resto de puntos del grupo."""
    usados = {RAIZ_ID}
    nodos = [{
        "id": RAIZ_ID, "nombre": "Acometida / entrada de energía", "nombre_simple": "Entrada de energía",
        "tipo": "acometida", "padre": None, "categoria": None, "tablero": None, "punto": None,
        "incluir": True, "factor_kw": None,
    }]
    grupos: dict[str, list[dict]] = {}
    for m in medidores:
        grupos.setdefault(m["tablero"], []).append(m)

    for tablero, puntos in grupos.items():
        general = next((m for m in puntos if _es_general(m["punto"], tablero)), None)
        cat_grupo = categoria_sugerida(tablero)
        if general:
            gid = _id(general["punto"], usados)
            nodos.append({
                "id": gid, "nombre": general["punto"],
                "nombre_simple": f"Tablero principal — {tablero.strip()}",
                "tipo": "tablero_general", "padre": RAIZ_ID,
                "categoria": categoria_sugerida(general["punto"], tablero),
                "tablero": tablero, "punto": general["punto"], "incluir": True,
                "factor_kw": general["factor_kw"],
            })
        else:
            gid = _id(tablero, usados)
            nodos.append({
                "id": gid, "nombre": tablero, "nombre_simple": tablero.strip(),
                "tipo": "tablero_general", "padre": RAIZ_ID, "categoria": cat_grupo,
                "tablero": None, "punto": None, "incluir": True, "factor_kw": None,
            })
        for m in puntos:
            if m is general:
                continue
            nodos.append({
                "id": _id(m["punto"], usados), "nombre": m["punto"],
                "nombre_simple": nombre_simple_sugerido(m["punto"]),
                "tipo": "tablero" if re.search(r"tablero|subtd|\btd\b", _norm(m["punto"])) else "carga",
                "padre": gid,
                "categoria": categoria_sugerida(m["punto"]) or cat_grupo,
                "tablero": m["tablero"], "punto": m["punto"], "incluir": True,
                "factor_kw": m["factor_kw"],
            })
    return {"propuesto": True, "nodos": nodos}


CATEGORIAS = ["climatizacion", "iluminacion", "tomacorrientes", "agua", "emergencia", "ventilacion"]

PROMPT_MAPA = """Eres ingeniera electricista en Perú. Te doy medidores de una tienda tal como los
nombró el instalador (tablero y punto de medición, a veces con siglas). Para cada uno decide qué uso
alimenta y responde SOLO este JSON:
{"medidores": [{"id": "...", "categoria": "climatizacion|iluminacion|tomacorrientes|agua|emergencia|ventilacion" o null,
                "nombre_simple": "nombre corto en español que entienda un gerente"}]}
Pistas: chiller/UMA/FCU/VRF/split = climatizacion; alumbrado/TD-A/luminarias = iluminacion;
bombas/cisterna = agua; extractores/inyectores = ventilacion; UPS/grupo/TGE = emergencia.
Si no estás segura, categoria null. No inventes medidores."""


def completar_con_ia(propuesta: dict, llamar) -> int:
    """Clasifica con IA los medidores hoja que las reglas no reconocieron.

    Solo toca hojas medidas: un tablero con hijos queda sin categoría a propósito
    (es mixto; ver medidores_por_categoria). `llamar(texto, sistema)` es el LLM
    en modo JSON (inyectado para poder probar sin red). Devuelve cuántos clasificó;
    si la IA falla, la propuesta queda como estaba."""
    con_hijos = {n["padre"] for n in propuesta["nodos"]}
    pendientes = {n["id"]: n for n in propuesta["nodos"]
                  if medido(n) and n["categoria"] is None and n["id"] not in con_hijos}
    if not pendientes:
        return 0
    entrada = json.dumps([{"id": i, "tablero": n["tablero"], "punto": n["punto"]} for i, n in pendientes.items()],
                         ensure_ascii=False)
    try:
        respuesta = llamar(entrada, PROMPT_MAPA)
    except Exception:
        logger.warning("No se pudo clasificar medidores con IA; quedan para la persona", exc_info=True)
        return 0
    n_ok = 0
    for x in respuesta.get("medidores", []) if isinstance(respuesta, dict) else []:
        nodo = pendientes.get(x.get("id"))
        if nodo is None or x.get("categoria") not in CATEGORIAS:
            continue
        nodo["categoria"] = x["categoria"]
        nodo["categoria_ia"] = True
        simple = (x.get("nombre_simple") or "").strip()
        if simple and nodo["nombre_simple"] == nodo["nombre"].strip():  # no pisa un nombre ya mejorado por regla
            nodo["nombre_simple"] = simple[:60]
        n_ok += 1
    return n_ok


class MapaInvalido(Exception):
    pass


def validar(mapa: dict, medidores: list[dict] | None = None) -> None:
    nodos = mapa.get("nodos", [])
    ids = [n["id"] for n in nodos]
    if len(ids) != len(set(ids)):
        raise MapaInvalido("Hay dos nodos con el mismo id.")
    por_id = {n["id"]: n for n in nodos}
    raices = [n for n in nodos if n["padre"] is None]
    if len(raices) != 1:
        raise MapaInvalido("Debe haber exactamente un nodo sin padre (la entrada de energía).")
    if not raices[0]["incluir"]:
        raise MapaInvalido("La entrada de energía no se puede excluir.")
    for n in nodos:
        if n["padre"] is not None and n["padre"] not in por_id:
            raise MapaInvalido(f"«{n['nombre_simple']}» depende de un nodo que no existe.")
        visto, actual = set(), n
        while actual["padre"] is not None:
            if actual["id"] in visto:
                raise MapaInvalido(f"Hay un ciclo: «{n['nombre_simple']}» depende de sí mismo.")
            visto.add(actual["id"])
            actual = por_id[actual["padre"]]
    if medidores is not None:
        validos = {(m["tablero"], m["punto"]) for m in medidores}
        for n in nodos:
            if n["punto"] is not None and (n["tablero"], n["punto"]) not in validos:
                raise MapaInvalido(f"El medidor «{n['punto']}» no está en el CSV.")


# ----------------------------------------------------------------------------
# Utilidades para el motor
# ----------------------------------------------------------------------------

def efectivos(mapa: dict) -> list[dict]:
    """Quita los nodos excluidos; sus hijos pasan a depender del abuelo."""
    por_id = {n["id"]: n for n in mapa["nodos"]}

    def padre_incluido(pid):
        while pid is not None and not por_id[pid]["incluir"]:
            pid = por_id[pid]["padre"]
        return pid

    out = []
    for n in mapa["nodos"]:
        if n["incluir"]:
            out.append({**n, "padre": padre_incluido(n["padre"])})
    return out


def hijos(nodos: list[dict]) -> dict[str | None, list[str]]:
    h: dict[str | None, list[str]] = {}
    for n in nodos:
        h.setdefault(n["padre"], []).append(n["id"])
    return h


def medido(n: dict) -> bool:
    return n.get("punto") is not None


def medidores_alto_nivel(nodos: list[dict], desde: str | None = None) -> list[dict]:
    """Nodos medidos sin ningun ancestro medido (bajo `desde`, o en todo el
    arbol). Sumarlos no cuenta dos veces la misma energia."""
    por_id = {n["id"]: n for n in nodos}
    h = hijos(nodos)
    inicio = [desde] if desde else h.get(None, [])
    out, pila = [], list(inicio)
    while pila:
        nid = pila.pop(0)
        n = por_id[nid]
        if medido(n) and nid != desde:
            out.append(n)
        else:
            pila.extend(h.get(nid, []))
    return out


def medidores_por_categoria(nodos: list[dict]) -> list[dict]:
    """Medidores que representan cada categoria sin doble conteo.

    Se baja desde la raiz y se toma el primer medidor *con categoria* de cada
    rama. Un tablero medido pero mixto (categoria null, p. ej. un general que
    alimenta aire + luces) no se toma si debajo hay medidores categorizados:
    se baja a ellos. Si debajo no hay nada categorizado, se toma tal cual
    (cuenta como "Otros")."""
    por_id = {n["id"]: n for n in nodos}
    h = hijos(nodos)
    memo: dict[str, bool] = {}

    def tiene_categorizado(nid: str) -> bool:
        if nid not in memo:
            n = por_id[nid]
            memo[nid] = (medido(n) and n["categoria"] is not None) or any(
                tiene_categorizado(c) for c in h.get(nid, []))
        return memo[nid]

    out: list[dict] = []

    def visitar(nid: str) -> None:
        n = por_id[nid]
        if medido(n) and (n["categoria"] is not None or not any(tiene_categorizado(c) for c in h.get(nid, []))):
            out.append(n)
            return
        for c in h.get(nid, []):
            visitar(c)

    for r in h.get(None, []):
        visitar(r)
    return out


NIVEL_TIPO = {"acometida": 0, "transformador": 1, "tablero_general": 2, "tablero": 3, "carga": 3}


def niveles(nodos: list[dict]) -> dict[str, int]:
    """Columna del grafo (specs/06, 0-3) segun el tipo, garantizando que cada
    hijo quede a la derecha de su padre."""
    por_id = {n["id"]: n for n in nodos}
    h = hijos(nodos)
    out: dict[str, int] = {}

    def asignar(nid, minimo):
        nivel = max(NIVEL_TIPO.get(por_id[nid]["tipo"], 3), minimo)
        out[nid] = min(nivel, 3)
        for c in h.get(nid, []):
            asignar(c, out[nid] + 1)

    for r in h.get(None, []):
        asignar(r, 0)
    return out
