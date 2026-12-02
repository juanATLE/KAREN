"""Paso 5 · Orquesta el motor para una tienda, en un hilo, con progreso en estado.json."""
import logging
import threading
import traceback

import duckdb

from . import almacen as A
from . import consumo as C
from . import mapa as M
from .analisis import Analisis

logger = logging.getLogger("karen.motor")
_en_curso: set[str] = set()
_lock = threading.Lock()


class PasosIncompletos(Exception):
    pass


def _estado(tid, estado, paso, progreso, avisos=None, error=None):
    A.escribir(tid, "estado.json", {"estado": estado, "paso": paso, "progreso": progreso,
                                    "avisos": avisos or [], "error": error})


def verificar(tid: str) -> None:
    pasos = A.tienda(tid)["pasos"]
    falta = [p for p in ("recibos", "consumo", "mapa") if not pasos[p]]
    if falta:
        nombres = {"recibos": "confirmar los recibos", "consumo": "subir el CSV", "mapa": "confirmar el mapa"}
        raise PasosIncompletos("Falta " + ", ".join(nombres[f] for f in falta) + ".")


def procesar(tid: str) -> None:
    """Corre todo el motor (bloqueante). Deja el resultado en data/tiendas/<tid>/."""
    try:
        config = A.leer(tid, "config.json")
        recibos = [r["campos"] for r in A.leer(tid, "recibos.json")["recibos"]]
        preview = A.leer(tid, "consumo_preview.json")
        mapa = A.leer(tid, "mapa.json")
        nodos = M.efectivos(mapa)

        _estado(tid, "procesando", "Leyendo el consumo de los medidores", 0.1)
        factores = {(n["tablero"], n["punto"]): float(n.get("factor_kw") or 1.0) for n in nodos if M.medido(n)}
        con = duckdb.connect()
        C.preparar(con, A.carpeta(tid) / "base.parquet", factores)

        _estado(tid, "procesando", "Buscando dónde se puede ahorrar", 0.45)
        an = Analisis(con, config, recibos, nodos, preview.get("intervalo_min", 1.0))
        hallazgos = an.hallazgos()

        _estado(tid, "procesando", "Armando el mapa de la tienda", 0.7)
        salidas = {
            "hallazgos.json": {"mock": False, "hallazgos": hallazgos},
            "resumen.json": an.resumen(hallazgos),
            "unifilar.json": an.unifilar(hallazgos),
            "perfiles.json": an.perfiles(),
            "recibos_api.json": an.recibos_api(),
            "recibos_detalle.json": an.recibos_detalle(),
        }
        _estado(tid, "procesando", "Guardando resultados", 0.9)
        for nombre, data in salidas.items():
            A.escribir(tid, nombre, data)
        _estado(tid, "lista", "Listo", 1.0, list(dict.fromkeys(an.avisos)))
    except Exception as e:
        logger.error("Motor fallo para %s:\n%s", tid, traceback.format_exc())
        _estado(tid, "error", "Error", 0.0, error=f"No pudimos procesar la tienda: {e}")
    finally:
        with _lock:
            _en_curso.discard(tid)


def en_curso(tid: str) -> bool:
    with _lock:
        return tid in _en_curso


def lanzar(tid: str) -> dict:
    verificar(tid)
    with _lock:
        if tid in _en_curso:
            return A.leer(tid, "estado.json")
        _en_curso.add(tid)
    _estado(tid, "procesando", "Empezando", 0.02)
    threading.Thread(target=procesar, args=(tid,), daemon=True).start()
    return A.leer(tid, "estado.json")
