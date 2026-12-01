"""Backend del Agente de Eficiencia.

Hoy sirve los mocks de /mocks cumpliendo contracts/openapi.yaml.
Para pasar un endpoint a datos reales, reemplaza su función y pon "mock": False.
"""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

MOCKS = Path(__file__).resolve().parent.parent / "mocks"
DATOS = Path(__file__).resolve().parent.parent / "data"

app = FastAPI(title="Agente de Eficiencia Energética", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
ESTATICOS = DATOS / "static"  # solo imagenes pensadas para servirse publicamente
if ESTATICOS.exists():
    app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")


def mock(nombre: str) -> dict:
    ruta = MOCKS / f"{nombre}.json"
    if not ruta.exists():
        raise HTTPException(404, f"No hay mock {nombre}")
    return json.loads(ruta.read_text(encoding="utf-8"))


def real(nombre: str) -> dict:
    """Carga un JSON ya calculado con datos reales desde data/ (fuera de git).
    Si todavia no existe, cae de vuelta al mock correspondiente."""
    ruta = DATOS / f"{nombre}.json"
    if not ruta.exists():
        return mock(nombre)
    return json.loads(ruta.read_text(encoding="utf-8"))


@app.get("/api/resumen")
def resumen():
    return real("resumen")


@app.get("/api/hallazgos")
def hallazgos():
    return real("hallazgos")


@app.get("/api/hallazgos/{id}")
def hallazgo(id: str):
    for h in real("hallazgos")["hallazgos"]:
        if h["id"] == id:
            return h
    raise HTTPException(404, "Hallazgo no existe")


@app.get("/api/unifilar")
def unifilar():
    return real("unifilar")


@app.get("/api/tableros/{id}/perfil")
def perfil(id: str, mes: str | None = None):
    data = mock("perfil_TF-AA")  # mismo perfil de ejemplo para cualquier tablero
    data["tablero_id"] = id
    return data


@app.get("/api/recibos")
def recibos():
    return real("recibos_api")


@app.get("/api/recibos/{mes}")
def recibo(mes: str):
    data = mock("recibo_2026-09")
    data["mes"] = mes
    return data


class SimularRequest(BaseModel):
    accion: str
    parametros: dict = {}


@app.post("/api/simular")
def simular(req: SimularRequest):
    return mock("simular")


class ChatRequest(BaseModel):
    mensaje: str
    historial: list[dict] = []


@app.post("/api/chat")
def chat(req: ChatRequest):
    respaldo = mock("chat_respaldo")["respuestas"]
    r = respaldo.get(req.mensaje.strip())
    if r:
        return {"mock": True, **r}
    return {
        "mock": True,
        "respuesta": "Todavía estoy aprendiendo sobre tu tienda. Prueba con una de las preguntas sugeridas.",
        "herramientas_usadas": [],
        "referencias": [],
    }
