"""Acceso a los datos del agente (mocks/ y data/), sin FastAPI de por medio.

Separado de main.py para que agente.py (el chat) pueda llamar a estas mismas
funciones como "herramientas" sin crear un ciclo de imports.
"""
import json
from pathlib import Path

MOCKS = Path(__file__).resolve().parent.parent / "mocks"
DATOS = Path(__file__).resolve().parent.parent / "data"


class NoEncontrado(Exception):
    pass


def mock(nombre: str) -> dict:
    ruta = MOCKS / f"{nombre}.json"
    if not ruta.exists():
        raise NoEncontrado(f"No hay mock {nombre}")
    return json.loads(ruta.read_text(encoding="utf-8"))


def real(nombre: str) -> dict:
    """Carga un JSON ya calculado con datos reales desde data/ (fuera de git).
    Si todavia no existe, cae de vuelta al mock correspondiente."""
    ruta = DATOS / f"{nombre}.json"
    if not ruta.exists():
        return mock(nombre)
    return json.loads(ruta.read_text(encoding="utf-8"))


def get_resumen() -> dict:
    return real("resumen")


def get_hallazgos() -> dict:
    return real("hallazgos")


def get_hallazgo(id: str) -> dict:
    for h in real("hallazgos")["hallazgos"]:
        if h["id"] == id:
            return h
    raise NoEncontrado(f"Hallazgo {id} no existe")


def get_unifilar() -> dict:
    return real("unifilar")


def get_perfil(tablero_id: str, mes: str | None = None) -> dict:
    """Perfil real (data/perfiles.json, pipeline/08_perfiles.py). Si el nodo no
    tiene medidor o el archivo no existe, devuelve el perfil de ejemplo con mock=true."""
    ruta = DATOS / "perfiles.json"
    if ruta.exists():
        perfiles = json.loads(ruta.read_text(encoding="utf-8"))
        if tablero_id in perfiles:
            return perfiles[tablero_id]
    data = mock("perfil_TF-AA")
    data["tablero_id"] = tablero_id
    data["mock"] = True
    return data


def get_recibos() -> dict:
    return real("recibos_api")


def get_recibo(mes: str) -> dict:
    data = mock("recibo_2026-09")
    data["mes"] = mes
    return data


def get_simular(accion: str, parametros: dict | None = None) -> dict:
    return mock("simular")
