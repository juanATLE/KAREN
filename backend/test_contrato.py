"""Verifica que cada endpoint cumpla contracts/openapi.yaml.

Uso:  cd backend && pip install pytest httpx pyyaml jsonschema && pytest -q
Corre esto antes de cada push. Si falla, o el backend rompió el contrato
o el contrato cambió sin actualizar el backend.
"""
import json
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator

from main import app

SPEC = yaml.safe_load((Path(__file__).parent.parent / "contracts" / "openapi.yaml").read_text(encoding="utf-8"))
COMPS = SPEC["components"]["schemas"]
client = TestClient(app)


def schema(path, method):
    s = dict(SPEC["paths"][path][method]["responses"]["200"]["content"]["application/json"]["schema"])
    s["$defs"] = COMPS
    return json.loads(json.dumps(s).replace("#/components/schemas/", "#/$defs/"))


CASOS = [
    ("/resumen", "get", "/api/resumen", None),
    ("/hallazgos", "get", "/api/hallazgos", None),
    ("/hallazgos/{id}", "get", "/api/hallazgos/H1", None),
    ("/unifilar", "get", "/api/unifilar", None),
    ("/tableros/{id}/perfil", "get", "/api/tableros/TF-AA/perfil", None),
    ("/recibos", "get", "/api/recibos", None),
    ("/recibos/{mes}", "get", "/api/recibos/2026-09", None),
    ("/simular", "post", "/api/simular", {"accion": "reducir_pico_19h"}),
    ("/chat", "post", "/api/chat", {"mensaje": "¿Qué hago primero?"}),
]


@pytest.mark.parametrize("path,method,url,body", CASOS)
def test_cumple_contrato(path, method, url, body):
    r = client.get(url) if method == "get" else client.post(url, json=body)
    assert r.status_code == 200
    errores = list(Draft202012Validator(schema(path, method)).iter_errors(r.json()))
    assert not errores, errores[0].message
