"""Archivos por tienda: data/tiendas/<id>/ (fuera de git, como todo data/).

Estructura de una tienda:
  config.json            TiendaConfig
  recibos/*.pdf          PDFs subidos
  recibos.json           RecibosExtraidos (revisados por la persona)
  consumo.csv            CSV subido
  base.parquet           CSV normalizado (ts, tablero, punto, p_raw, ea, er)
  consumo_preview.json   ConsumoPreview
  mapa.json              Mapa confirmado
  estado.json            EstadoProceso
  resumen.json, hallazgos.json, unifilar.json, perfiles.json,
  recibos_api.json, recibos_detalle.json   (salidas del motor)

`salaverry` es la demo: vive en data/ (pipeline/ manual) y es de solo lectura.
"""
import json
import re
import shutil
import unicodedata
from pathlib import Path

DATOS = Path(__file__).resolve().parent.parent.parent / "data"
DEMO_ID = "salaverry"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,48}$")

DEMO_CONFIG = {
    "nombre": "Tiendas Peruanas – Salaverry",
    "horario_apertura": "09:00",
    "horario_cierre": "22:00",
    "proveedor": "Kallpa",
    "tipo_cliente": "libre",
    "tc": 3.5,
}


class TiendaInvalida(Exception):
    pass


def raiz_tiendas() -> Path:
    # Funcion (no constante) para que los tests puedan redirigirla.
    return DATOS / "tiendas"


def validar_id(tienda_id: str) -> str:
    """Evita rutas fuera de data/tiendas (p. ej. '../'): solo [a-z0-9-]."""
    if not isinstance(tienda_id, str) or not ID_RE.match(tienda_id):
        raise TiendaInvalida(f"id de tienda invalido: {tienda_id!r}")
    return tienda_id


def carpeta(tienda_id: str | None) -> Path:
    """Carpeta de datos de la tienda. None o 'salaverry' -> data/ (demo)."""
    if tienda_id in (None, "", DEMO_ID):
        return DATOS
    return raiz_tiendas() / validar_id(tienda_id)


def slug(nombre: str) -> str:
    s = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40] or "tienda"
    return s


def nuevo_id(nombre: str) -> str:
    base = slug(nombre)
    if base == DEMO_ID:
        base = f"{base}-2"
    candidato, n = base, 2
    while (raiz_tiendas() / candidato).exists():
        candidato = f"{base}-{n}"
        n += 1
    return candidato


def leer(tienda_id: str | None, nombre: str, defecto=None):
    ruta = carpeta(tienda_id) / nombre
    if not ruta.exists():
        return defecto
    return json.loads(ruta.read_text(encoding="utf-8"))


def escribir(tienda_id: str, nombre: str, data) -> None:
    if tienda_id == DEMO_ID:
        raise TiendaInvalida("La tienda demo es de solo lectura")
    ruta = carpeta(tienda_id) / nombre
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(ruta)  # escritura atomica: el frontend nunca lee un JSON a medias


def eliminar(tienda_id: str) -> None:
    """Borra la carpeta de una tienda (recibos, CSV, resultados). Nunca la demo:
    su carpeta es data/ completo. Se comprueba que la ruta quede dentro de
    data/tiendas antes de borrar nada."""
    if tienda_id in (None, "", DEMO_ID):
        raise TiendaInvalida("La tienda demo no se puede eliminar")
    raiz = raiz_tiendas().resolve()
    ruta = carpeta(tienda_id).resolve()
    if ruta.parent != raiz:
        raise TiendaInvalida(f"Ruta fuera de las tiendas: {tienda_id!r}")
    shutil.rmtree(ruta)


def existe(tienda_id: str) -> bool:
    if tienda_id == DEMO_ID:
        return True
    return (carpeta(tienda_id) / "config.json").exists()


def tienda(tienda_id: str) -> dict:
    """Esquema Tienda del contrato."""
    if tienda_id == DEMO_ID:
        return {
            "id": DEMO_ID, "config": DEMO_CONFIG, "estado": "lista", "es_demo": True,
            "pasos": {"datos": True, "recibos": True, "consumo": True, "mapa": True, "procesada": True},
        }
    config = leer(tienda_id, "config.json")
    if config is None:
        raise KeyError(tienda_id)
    recibos = leer(tienda_id, "recibos.json")
    mapa = leer(tienda_id, "mapa.json")
    estado = leer(tienda_id, "estado.json", {"estado": "pendiente"})
    pasos = {
        "datos": True,
        "recibos": bool(recibos and recibos["recibos"] and not any(r["faltantes"] for r in recibos["recibos"])),
        "consumo": (carpeta(tienda_id) / "consumo_preview.json").exists(),
        "mapa": bool(mapa and not mapa.get("propuesto", True)),
        "procesada": estado.get("estado") == "lista",
    }
    estado_tienda = {"procesando": "procesando", "lista": "lista", "error": "error"}.get(
        estado.get("estado"), "borrador")
    return {"id": tienda_id, "config": config, "estado": estado_tienda, "es_demo": False, "pasos": pasos}


def listar() -> list[dict]:
    out = [tienda(DEMO_ID)]
    raiz = raiz_tiendas()
    if raiz.exists():
        for d in sorted(raiz.iterdir()):
            if d.is_dir() and ID_RE.match(d.name) and (d / "config.json").exists():
                out.append(tienda(d.name))
    return out
