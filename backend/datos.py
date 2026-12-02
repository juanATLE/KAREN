"""Acceso a los datos del agente (mocks/ y data/), sin FastAPI de por medio.

Separado de main.py para que agente.py (el chat) pueda llamar a estas mismas
funciones como "herramientas" sin crear un ciclo de imports.

Cada funcion recibe `tienda` (specs/07-multitienda.md):
- None / "salaverry": la demo, en data/ (pipeline/ manual), con mocks/ como respaldo.
- otra: data/tiendas/<id>/ (salidas del motor). Sin respaldo de mocks: si la
  tienda no fue procesada se lanza NoEncontrado.
"""
import json
from pathlib import Path

from motor import almacen

MOCKS = Path(__file__).resolve().parent.parent / "mocks"
DATOS = almacen.DATOS


class NoEncontrado(Exception):
    pass


def _es_demo(tienda: str | None) -> bool:
    return tienda in (None, "", almacen.DEMO_ID)


def mock(nombre: str) -> dict:
    ruta = MOCKS / f"{nombre}.json"
    if not ruta.exists():
        raise NoEncontrado(f"No hay mock {nombre}")
    return json.loads(ruta.read_text(encoding="utf-8"))


def real(nombre: str, tienda: str | None = None) -> dict:
    """JSON ya calculado con datos reales. Para la demo, si todavia no existe,
    cae de vuelta al mock correspondiente."""
    try:
        ruta = almacen.carpeta(tienda) / f"{nombre}.json"
    except almacen.TiendaInvalida as e:
        raise NoEncontrado(str(e))
    if ruta.exists():
        return json.loads(ruta.read_text(encoding="utf-8"))
    if _es_demo(tienda):
        return mock(nombre)
    raise NoEncontrado(f"La tienda {tienda} todavía no fue procesada")


def get_resumen(tienda: str | None = None) -> dict:
    return real("resumen", tienda)


def get_hallazgos(tienda: str | None = None) -> dict:
    return real("hallazgos", tienda)


def get_hallazgo(id: str, tienda: str | None = None) -> dict:
    for h in real("hallazgos", tienda)["hallazgos"]:
        if h["id"] == id:
            return h
    raise NoEncontrado(f"Hallazgo {id} no existe")


def get_unifilar(tienda: str | None = None) -> dict:
    return real("unifilar", tienda)


def _perfil_ejemplo(tablero_id: str) -> dict:
    data = mock("perfil_TF-AA")
    data["tablero_id"] = tablero_id
    data["mock"] = True
    return data


def get_perfil(tablero_id: str, mes: str | None = None, tienda: str | None = None) -> dict:
    """Perfil real (demo: pipeline/08_perfiles.py; otras: motor). Si el nodo no
    tiene medidor devuelve el perfil de ejemplo con mock=true."""
    try:
        perfiles = real("perfiles", tienda)
    except NoEncontrado:
        if _es_demo(tienda):
            return _perfil_ejemplo(tablero_id)
        raise
    if tablero_id in perfiles:
        return perfiles[tablero_id]
    return _perfil_ejemplo(tablero_id)


def get_recibos(tienda: str | None = None) -> dict:
    return real("recibos_api", tienda)


def get_recibo(mes: str, tienda: str | None = None) -> dict:
    if _es_demo(tienda):
        # Recibos Kallpa reales extraídos por pipeline/01_recibos.py (lista con todos los campos).
        ruta = DATOS / "recibos_detalle.json"
        if not ruta.exists():
            data = mock("recibo_2026-09")
            if mes != data["mes"]:
                raise NoEncontrado(f"No hay recibo de {mes}")
            return data
        from motor.plantillas import kallpa

        for raw in json.loads(ruta.read_text(encoding="utf-8")):
            if raw["mes"] == mes:
                return kallpa.detalle(raw, almacen.DEMO_CONFIG["tc"])
        raise NoEncontrado(f"No hay recibo de {mes}")
    detalle = real("recibos_detalle", tienda)
    if mes not in detalle:
        raise NoEncontrado(f"No hay recibo de {mes}")
    return detalle[mes]


def get_simular(accion: str, parametros: dict | None = None, tienda: str | None = None) -> dict:
    """Simulación con los hallazgos reales de la tienda (motor/simulador.py)."""
    from motor import simulador

    try:
        return simulador.simular(accion, parametros, get_hallazgos(tienda)["hallazgos"])
    except simulador.NoAplica as e:
        raise NoEncontrado(str(e))
