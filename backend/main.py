"""Backend del Agente de Eficiencia.

Sirve datos reales cuando existen en data/ (ver pipeline/), con mocks/ como
respaldo. El chat usa agente.py (LLM con herramientas, specs/03-agente.md).
"""
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

import agente
import datos

app = FastAPI(title="Agente de Eficiencia Energética", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
ESTATICOS = datos.DATOS / "static"  # solo imagenes pensadas para servirse publicamente
if ESTATICOS.exists():
    app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")


@app.get("/api/resumen")
def resumen():
    return datos.get_resumen()


@app.get("/api/hallazgos")
def hallazgos():
    return datos.get_hallazgos()


@app.get("/api/hallazgos/{id}")
def hallazgo(id: str):
    try:
        return datos.get_hallazgo(id)
    except datos.NoEncontrado:
        raise HTTPException(404, "Hallazgo no existe")


@app.get("/api/unifilar")
def unifilar():
    return datos.get_unifilar()


@app.get("/api/tableros/{id}/perfil")
def perfil(id: str, mes: str | None = None):
    return datos.get_perfil(id, mes)


@app.get("/api/recibos")
def recibos():
    return datos.get_recibos()


@app.get("/api/recibos/{mes}")
def recibo(mes: str):
    return datos.get_recibo(mes)


class SimularRequest(BaseModel):
    accion: str
    parametros: dict = {}


@app.post("/api/simular")
def simular(req: SimularRequest):
    return datos.get_simular(req.accion, req.parametros)


class ChatRequest(BaseModel):
    mensaje: str
    historial: list[dict] = []


@app.post("/api/chat")
def chat(req: ChatRequest):
    return agente.responder(req.mensaje, req.historial)
