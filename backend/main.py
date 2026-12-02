"""Backend de KAREN.

Sirve datos reales cuando existen en data/ (ver pipeline/), con mocks/ como
respaldo. El chat usa agente.py (LLM con herramientas, specs/03-agente.md).
Las tiendas nuevas se incorporan con el asistente de specs/07-multitienda.md
(motor/ en backend).
"""
import shutil
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

import agente  # noqa: E402
import datos  # noqa: E402
from motor import almacen, consumo, mapa, procesar, recibos  # noqa: E402

app = FastAPI(title="KAREN — Kernel de Análisis de Redes Eléctricas y Negocio", version="1.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
ESTATICOS = datos.DATOS / "static"  # solo imagenes pensadas para servirse publicamente
if ESTATICOS.exists():
    app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")

TiendaQ = Query(default=None, description="id de la tienda; por defecto salaverry")


def _servir(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except datos.NoEncontrado as e:
        raise HTTPException(404, str(e))


@app.get("/api/resumen")
def resumen(tienda: str | None = TiendaQ):
    return _servir(datos.get_resumen, tienda)


@app.get("/api/hallazgos")
def hallazgos(tienda: str | None = TiendaQ):
    return _servir(datos.get_hallazgos, tienda)


@app.get("/api/hallazgos/{id}")
def hallazgo(id: str, tienda: str | None = TiendaQ):
    return _servir(datos.get_hallazgo, id, tienda)


@app.get("/api/unifilar")
def unifilar(tienda: str | None = TiendaQ):
    return _servir(datos.get_unifilar, tienda)


@app.get("/api/tableros/{id}/perfil")
def perfil(id: str, mes: str | None = None, tienda: str | None = TiendaQ):
    return _servir(datos.get_perfil, id, mes, tienda)


@app.get("/api/recibos")
def recibos_serie(tienda: str | None = TiendaQ):
    return _servir(datos.get_recibos, tienda)


@app.get("/api/recibos/{mes}")
def recibo(mes: str, tienda: str | None = TiendaQ):
    return _servir(datos.get_recibo, mes, tienda)


class SimularRequest(BaseModel):
    accion: str
    parametros: dict = {}


@app.post("/api/simular")
def simular(req: SimularRequest, tienda: str | None = TiendaQ):
    return _servir(datos.get_simular, req.accion, req.parametros, tienda)


class ChatRequest(BaseModel):
    mensaje: str
    historial: list[dict] = []
    tienda: str | None = None


@app.post("/api/chat")
def chat(req: ChatRequest):
    return agente.responder(req.mensaje, req.historial, req.tienda)


# ---------------------------------------------------------------------------
# Tiendas: asistente "Nueva tienda" (specs/07-multitienda.md)
# ---------------------------------------------------------------------------

def _tienda_editable(tid: str) -> str:
    try:
        almacen.validar_id(tid)
    except almacen.TiendaInvalida:
        raise HTTPException(404, "Tienda no existe")
    if tid == almacen.DEMO_ID:
        raise HTTPException(403, "La tienda demo no se puede modificar")
    if not almacen.existe(tid):
        raise HTTPException(404, "Tienda no existe")
    return tid


class TiendaConfig(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    horario_apertura: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    horario_cierre: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    proveedor: str | None = Field(default=None, max_length=60)
    tipo_cliente: str = Field(default="libre", pattern=r"^(libre|regulado)$")
    tc: float = Field(gt=0, lt=100)


@app.get("/api/tiendas")
def tiendas():
    return {"tiendas": almacen.listar()}


@app.post("/api/tiendas")
def crear_tienda(cfg: TiendaConfig):
    tid = almacen.nuevo_id(cfg.nombre)
    almacen.escribir(tid, "config.json", cfg.model_dump())
    return almacen.tienda(tid)


@app.get("/api/tiendas/{tid}")
def ver_tienda(tid: str):
    try:
        almacen.validar_id(tid)
        if not almacen.existe(tid):
            raise KeyError(tid)
        return almacen.tienda(tid)
    except (almacen.TiendaInvalida, KeyError):
        raise HTTPException(404, "Tienda no existe")


@app.delete("/api/tiendas/{tid}", status_code=204)
def eliminar_tienda(tid: str):
    _tienda_editable(tid)  # 404 si no existe, 403 si es la demo
    if procesar.en_curso(tid):
        raise HTTPException(409, "La tienda se está analizando; espera a que termine para eliminarla")
    almacen.eliminar(tid)


def _limpiar(r: dict) -> dict:
    return {k: v for k, v in r.items() if not k.startswith("_")}


@app.get("/api/tiendas/{tid}/recibos")
def ver_recibos(tid: str):
    _tienda_editable(tid)
    return almacen.leer(tid, "recibos.json", {"recibos": []})


MAX_PDF = 15 * 1024 * 1024


@app.post("/api/tiendas/{tid}/recibos")
def subir_recibos(tid: str, archivos: list[UploadFile] = File(...)):
    _tienda_editable(tid)
    tc = float(almacen.leer(tid, "config.json")["tc"])
    carpeta = almacen.carpeta(tid) / "recibos"
    carpeta.mkdir(parents=True, exist_ok=True)
    actuales = almacen.leer(tid, "recibos.json", {"recibos": []})["recibos"]
    for f in archivos:
        nombre = Path(f.filename or "recibo.pdf").name  # sin rutas: evita escribir fuera de la carpeta
        if not nombre.lower().endswith(".pdf"):
            raise HTTPException(422, f"{nombre} no es un PDF")
        contenido = f.file.read(MAX_PDF + 1)
        if len(contenido) > MAX_PDF:
            raise HTTPException(422, f"{nombre} pesa más de 15 MB")
        ruta = carpeta / nombre
        ruta.write_bytes(contenido)
        actuales = [r for r in actuales if r["archivo"] != nombre]
        actuales.append(_limpiar(recibos.extraer(ruta, tc)))
    validados = recibos.validar(actuales)
    validados.sort(key=lambda r: r["campos"].get("mes") or "9999")
    almacen.escribir(tid, "recibos.json", {"recibos": validados})
    return {"recibos": validados}


class ReciboEditado(BaseModel):
    archivo: str
    origen: str
    campos: dict
    avisos: list[str] = []
    faltantes: list[str] = []


class RecibosEditados(BaseModel):
    recibos: list[ReciboEditado]


@app.put("/api/tiendas/{tid}/recibos")
def guardar_recibos(tid: str, body: RecibosEditados):
    _tienda_editable(tid)
    lista = [r.model_dump() for r in body.recibos]
    for r in lista:
        r["campos"] = {k: r["campos"].get(k) for k in recibos.CAMPOS}
    validados = recibos.validar(lista)
    validados.sort(key=lambda r: r["campos"].get("mes") or "9999")
    almacen.escribir(tid, "recibos.json", {"recibos": validados})
    # Un recibo quitado de la lista se elimina también del disco (su PDF).
    conservar = {r["archivo"] for r in validados}
    carpeta = almacen.carpeta(tid) / "recibos"
    if carpeta.is_dir():
        for pdf in carpeta.glob("*.pdf"):
            if pdf.name not in conservar:
                pdf.unlink(missing_ok=True)
    return {"recibos": validados}


@app.get("/api/tiendas/{tid}/consumo")
def ver_consumo(tid: str):
    _tienda_editable(tid)
    prev = almacen.leer(tid, "consumo_preview.json")
    if prev is None:
        raise HTTPException(404, "Todavía no se subió el CSV")
    return prev


@app.post("/api/tiendas/{tid}/consumo")
def subir_consumo(tid: str, archivo: UploadFile = File(...)):
    _tienda_editable(tid)
    if not (archivo.filename or "").lower().endswith(".csv"):
        raise HTTPException(422, "El archivo debe ser .csv")
    carpeta = almacen.carpeta(tid)
    destino = carpeta / "consumo.csv"
    with destino.open("wb") as out:
        shutil.copyfileobj(archivo.file, out, length=4 * 1024 * 1024)
    try:
        prev = consumo.ingerir(destino, carpeta)
    except consumo.ColumnasFaltantes as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(422, f"No pudimos leer el CSV: {e}")
    almacen.escribir(tid, "consumo_preview.json", prev)
    # El CSV cambio: el mapa anterior puede no calzar con los medidores nuevos.
    (carpeta / "mapa.json").unlink(missing_ok=True)
    (carpeta / "mapa_propuesta.json").unlink(missing_ok=True)
    return prev


@app.get("/api/tiendas/{tid}/mapa")
def ver_mapa(tid: str):
    _tienda_editable(tid)
    guardado = almacen.leer(tid, "mapa.json")
    if guardado:
        return guardado
    propuesta = almacen.leer(tid, "mapa_propuesta.json")  # se calcula una vez por CSV (la IA cuesta)
    if propuesta:
        return propuesta
    prev = almacen.leer(tid, "consumo_preview.json")
    if prev is None:
        raise HTTPException(409, "Primero sube el CSV de consumo")
    propuesta = mapa.proponer(prev["medidores"])
    mapa.completar_con_ia(propuesta, recibos._llamar_llm)
    almacen.escribir(tid, "mapa_propuesta.json", propuesta)
    return propuesta


class MapaNodo(BaseModel):
    id: str = Field(min_length=1, max_length=60)
    nombre: str
    nombre_simple: str
    tipo: str = Field(pattern=r"^(acometida|transformador|tablero_general|tablero|carga)$")
    padre: str | None
    categoria: str | None
    tablero: str | None
    punto: str | None
    incluir: bool
    factor_kw: float | None = None
    categoria_ia: bool = False


class Mapa(BaseModel):
    propuesto: bool = False
    nodos: list[MapaNodo]


@app.put("/api/tiendas/{tid}/mapa")
def guardar_mapa(tid: str, body: Mapa):
    _tienda_editable(tid)
    prev = almacen.leer(tid, "consumo_preview.json")
    data = {"propuesto": False, "nodos": [n.model_dump() for n in body.nodos]}
    try:
        mapa.validar(data, prev["medidores"] if prev else None)
    except mapa.MapaInvalido as e:
        raise HTTPException(422, str(e))
    almacen.escribir(tid, "mapa.json", data)
    return data


@app.post("/api/tiendas/{tid}/procesar")
def lanzar_proceso(tid: str):
    _tienda_editable(tid)
    try:
        return procesar.lanzar(tid)
    except procesar.PasosIncompletos as e:
        raise HTTPException(409, str(e))


@app.get("/api/tiendas/{tid}/estado")
def estado(tid: str):
    if tid == almacen.DEMO_ID:
        return {"estado": "lista", "paso": "Listo", "progreso": 1.0, "avisos": [], "error": None}
    _tienda_editable(tid)
    return almacen.leer(tid, "estado.json",
                        {"estado": "pendiente", "paso": "", "progreso": 0.0, "avisos": [], "error": None})
