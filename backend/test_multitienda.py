"""Flujo completo del asistente "Nueva tienda" (specs/07-multitienda.md) con
una tienda sintetica que NO se parece a Salaverry: otros nombres de columnas,
otros tableros, lecturas cada 15 min y potencia ya en kW. Si el motor tuviera
algo fijo de Salaverry, esto falla.

Cada respuesta se valida contra contracts/openapi.yaml.
"""
import csv
import io
import json
import math
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator

import main
from motor import almacen, consumo, mapa as M, procesar

SPEC = yaml.safe_load((Path(__file__).parent.parent / "contracts" / "openapi.yaml").read_text(encoding="utf-8"))


def valida(nombre_schema: str, data) -> None:
    s = {"$ref": f"#/$defs/{nombre_schema}", "$defs": SPEC["components"]["schemas"]}
    s = json.loads(json.dumps(s).replace("#/components/schemas/", "#/$defs/"))
    errores = list(Draft202012Validator(s).iter_errors(data))
    assert not errores, f"{nombre_schema}: {errores[0].message}"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(almacen, "raiz_tiendas", lambda: tmp_path / "tiendas")

    def sin_red(*_a, **_k):  # las pruebas nunca llaman al LLM real
        raise RuntimeError("LLM deshabilitado en pruebas")

    monkeypatch.setattr(main.recibos, "_llamar_llm", sin_red)
    return TestClient(main.app)


def csv_sintetico() -> bytes:
    """2 meses, 15 min. Grupo 'Principal' con su general + aire + luces;
    grupo 'Cocina' sin general (debe crear agrupador)."""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["fecha_hora", "Panel", "Medidor", "kW", "kWh"])
    t = datetime(2025, 1, 1)
    contadores = {}
    while t < datetime(2025, 3, 1):
        h = t.hour + t.minute / 60
        abierto = 10 <= h < 21
        aire = 80 + 40 * math.sin(math.pi * (h - 10) / 11) if abierto else 2
        luces = 30 if abierto else 9  # luces que quedan prendidas de noche
        horno = 15 if abierto else 0.5
        filas = [("Principal", "General Principal", aire + luces), ("Principal", "Aire acondicionado", aire),
                 ("Principal", "Alumbrado salon", luces), ("Cocina", "Horno", horno)]
        for panel, medidor, kw in filas:
            contadores[medidor] = contadores.get(medidor, 1000.0) + kw * 0.25
            w.writerow([t.strftime("%Y-%m-%d %H:%M"), panel, medidor, round(kw, 3), round(contadores[medidor], 3)])
        t += timedelta(minutes=15)
    return buf.getvalue().encode("utf-8")


RECIBOS = [
    {"mes": "2025-01", "total_soles": 30000, "energia_total_mwh": 60, "precio_energia_usd_mwh": 40,
     "demanda_max_hfp_kw": 150, "potencia_contratada_hfp_kw": 155, "demanda_coincidente_kw": 140,
     "demanda_coincidente_fecha": "15/01/2025 19:00", "costo_potencia_soles_kw": 60, "reactiva_exceso_soles": 300},
    {"mes": "2025-02", "total_soles": 45000, "energia_total_mwh": 55, "precio_energia_usd_mwh": 95,
     "demanda_max_hfp_kw": 152, "potencia_contratada_hfp_kw": 155, "demanda_coincidente_kw": 145,
     "demanda_coincidente_fecha": "12/02/2025 19:15", "costo_potencia_soles_kw": 62, "reactiva_exceso_soles": 350},
]


def test_flujo_completo(client):
    # Paso 1
    r = client.post("/api/tiendas", json={"nombre": "Tienda Prueba Norte", "horario_apertura": "10:00",
                                          "horario_cierre": "21:00", "tc": 3.7, "proveedor": "Engie"})
    assert r.status_code == 200
    valida("Tienda", r.json())
    tid = r.json()["id"]
    assert tid == "tienda-prueba-norte" and r.json()["estado"] == "borrador"

    # Procesar sin pasos previos -> 409
    assert client.post(f"/api/tiendas/{tid}/procesar").status_code == 409

    # Paso 2 (manual, como si la persona los tipeara)
    cuerpo = {"recibos": [{"archivo": f"{c['mes']}.pdf", "origen": "manual", "campos": c,
                           "avisos": [], "faltantes": []} for c in RECIBOS]}
    r = client.put(f"/api/tiendas/{tid}/recibos", json=cuerpo)
    assert r.status_code == 200
    valida("RecibosExtraidos", r.json())
    assert all(not x["faltantes"] for x in r.json()["recibos"])

    # Paso 3
    r = client.post(f"/api/tiendas/{tid}/consumo", files={"archivo": ("medidores.csv", csv_sintetico(), "text/csv")})
    assert r.status_code == 200, r.text
    prev = r.json()
    valida("ConsumoPreview", prev)
    assert prev["columnas"]["potencia"] == "kW" and prev["columnas"]["tablero"] == "Panel"
    assert {m["unidad_detectada"] for m in prev["medidores"]} == {"kW"}
    assert prev["intervalo_min"] == 15

    # Paso 4: propuesta
    r = client.get(f"/api/tiendas/{tid}/mapa")
    valida("Mapa", r.json())
    nodos = {n["nombre"]: n for n in r.json()["nodos"]}
    assert nodos["General Principal"]["tipo"] == "tablero_general"
    assert nodos["Aire acondicionado"]["padre"] == nodos["General Principal"]["id"]
    assert nodos["Aire acondicionado"]["categoria"] == "climatizacion"
    assert nodos["Alumbrado salon"]["categoria"] == "iluminacion"
    assert nodos["Cocina"]["punto"] is None  # agrupador sin medidor
    # Mapa con ciclo -> 422
    malo = json.loads(json.dumps(r.json()))
    a, b = malo["nodos"][1], malo["nodos"][2]
    a["padre"], b["padre"] = b["id"], a["id"]
    assert client.put(f"/api/tiendas/{tid}/mapa", json=malo).status_code == 422
    r = client.put(f"/api/tiendas/{tid}/mapa", json=r.json())
    assert r.status_code == 200 and r.json()["propuesto"] is False

    # Paso 5 (sincrono en el test)
    assert client.get(f"/api/tiendas/{tid}").json()["pasos"] == {
        "datos": True, "recibos": True, "consumo": True, "mapa": True, "procesada": False}
    procesar.procesar(tid)
    est = client.get(f"/api/tiendas/{tid}/estado").json()
    valida("EstadoProceso", est)
    assert est["estado"] == "lista", est

    # Salidas con el mismo contrato que la demo
    q = f"?tienda={tid}"
    res = client.get("/api/resumen" + q).json()
    valida("Resumen", res)
    assert res["tienda"] == "Tienda Prueba Norte" and res["periodo"] == "ene–feb 2025"
    hz = {h["id"]: h for h in client.get("/api/hallazgos" + q).json()["hallazgos"]}
    for h in hz.values():
        valida("Hallazgo", h)
    assert set(hz) == {"H1", "H2", "H3", "H4", "H5"}
    assert hz["H3"]["ahorro_anual_soles"]["max"] > 0  # luces prendidas de noche
    assert "Engie" in hz["H5"]["accion"]["que"]
    uni = client.get("/api/unifilar" + q).json()
    valida("Unifilar", uni)
    assert any(n["id"] == "NO-MEDIDO" for n in uni["nodos"])
    aire = next(n for n in uni["nodos"] if n["nombre"] == "Aire acondicionado")
    perfil = client.get(f"/api/tableros/{aire['id']}/perfil" + q).json()
    valida("Perfil", perfil)
    assert perfil["mock"] is False and max(perfil["perfil_24h"]["laborable"]) > 100
    valida("ReciboDetalle", client.get("/api/recibos/2025-02" + q).json())
    assert client.get("/api/recibos" + q).json()["tc_supuesto"] == 3.7
    assert client.get("/api/tiendas").json()["tiendas"][1]["estado"] == "lista"


def test_demo_es_solo_lectura(client):
    assert client.put("/api/tiendas/salaverry/mapa", json={"nodos": []}).status_code == 403
    valida("Tienda", client.get("/api/tiendas/salaverry").json())


@pytest.mark.parametrize("tid", ["..", "../data", "A B", "x" * 80])
def test_ids_invalidos(client, tid):
    assert client.get(f"/api/tiendas/{tid}/mapa").status_code == 404
    assert client.get("/api/resumen", params={"tienda": tid}).status_code == 404


def test_tienda_sin_procesar_da_404(client):
    tid = client.post("/api/tiendas", json={"nombre": "Vacia", "horario_apertura": "09:00",
                                            "horario_cierre": "22:00", "tc": 3.5}).json()["id"]
    assert client.get("/api/resumen", params={"tienda": tid}).status_code == 404


def test_eliminar_tienda(client):
    tid = client.post("/api/tiendas", json={"nombre": "Para borrar", "horario_apertura": "09:00",
                                            "horario_cierre": "22:00", "tc": 3.7}).json()["id"]
    (almacen.carpeta(tid) / "recibos").mkdir(parents=True)
    (almacen.carpeta(tid) / "recibos" / "x.pdf").write_bytes(b"%PDF")
    assert client.delete(f"/api/tiendas/{tid}").status_code == 204
    assert not almacen.carpeta(tid).exists()
    assert tid not in [t["id"] for t in client.get("/api/tiendas").json()["tiendas"]]
    assert client.delete(f"/api/tiendas/{tid}").status_code == 404
    assert client.delete("/api/tiendas/salaverry").status_code == 403
    assert client.delete("/api/tiendas/..").status_code == 404
    assert almacen.DATOS.exists()  # la demo (data/) sigue intacta


def test_recibo_demo_es_real_y_cambia_por_mes(client):
    a = client.get("/api/recibos/2026-04").json()
    b = client.get("/api/recibos/2026-09").json()
    if a.get("mock"):  # sin data/ (p. ej. en CI) la demo usa el mock
        return
    valida("ReciboDetalle", a)
    assert a["total_soles"] != b["total_soles"]
    for r in (a, b):  # los cargos suman el total del recibo
        assert abs(sum(c["monto_soles"] for c in r["cargos"]) - r["total_soles"]) < 1
    assert client.get("/api/recibos/2030-01").status_code == 404


def test_simulador_escala_el_hallazgo_real():
    from motor import simulador as S
    hallazgos = [{"id": "H1", "titulo": "Pico", "ahorro_anual_soles": {"min": 48000, "max": 72000},
                  "inversion_soles": {"min": 0, "max": 3000}}]
    base = S.simular("reducir_pico_19h", None, hallazgos)
    assert base["mock"] is False and base["ahorro_anual_soles"] == 60000  # escenario base 25% = central
    doble = S.simular("reducir_pico_19h", {"reduccion_pct": 50}, hallazgos)
    assert doble["ahorro_anual_soles"] == 120000
    tope = S.simular("reducir_pico_19h", {"reduccion_pct": 400}, hallazgos)  # se acota al máximo (50%)
    assert tope["parametros_usados"] == {"reduccion_pct": 50.0}
    valida("SimularResponse", base)
    with pytest.raises(S.NoAplica):
        S.simular("instalar_condensadores", None, hallazgos)  # sin H2 no se inventa


def test_simular_demo_usa_datos_reales(client):
    r = client.post("/api/simular", json={"accion": "reducir_pico_19h", "parametros": {"reduccion_pct": 25}})
    assert r.status_code == 200 and r.json()["mock"] is False
    valida("SimularResponse", r.json())


def test_ia_clasifica_solo_hojas_sin_categoria():
    propuesta = M.proponer([
        {"tablero": "TG", "punto": "General TG", "factor_kw": 1},
        {"tablero": "TG", "punto": "FCU-03", "factor_kw": 1},       # sigla que las reglas no conocen
        {"tablero": "TG", "punto": "Alumbrado patio", "factor_kw": 1},
    ])
    vistos = []

    def falso_llm(texto, sistema):
        vistos.extend(x["punto"] for x in json.loads(texto))
        return {"medidores": [{"id": n["id"], "categoria": "climatizacion", "nombre_simple": "Fan coil 3"}
                              for n in propuesta["nodos"] if n["punto"] == "FCU-03"]}

    assert M.completar_con_ia(propuesta, falso_llm) == 1
    assert vistos == ["FCU-03"]  # ni el general (mixto) ni lo que ya clasificó la regla
    fcu = next(n for n in propuesta["nodos"] if n["punto"] == "FCU-03")
    assert fcu["categoria"] == "climatizacion" and fcu["categoria_ia"] and fcu["nombre_simple"] == "Fan coil 3"
    general = next(n for n in propuesta["nodos"] if n["punto"] == "General TG")
    assert general["categoria"] is None
    assert M.completar_con_ia(M.proponer([{"tablero": "X", "punto": "Q-1", "factor_kw": 1}]),
                              lambda *_: 1 / 0) == 0  # si la IA falla, queda para la persona


def test_quitar_recibo_borra_su_pdf(client):
    tid = client.post("/api/tiendas", json={"nombre": "Borra", "horario_apertura": "09:00",
                                            "horario_cierre": "22:00", "tc": 3.7}).json()["id"]
    carpeta = almacen.carpeta(tid) / "recibos"
    carpeta.mkdir(parents=True)
    for c in RECIBOS:
        (carpeta / f"{c['mes']}.pdf").write_bytes(b"%PDF-1.4")
    (carpeta / "notas.txt").write_text("no es un recibo")
    uno = lambda c: {"archivo": f"{c['mes']}.pdf", "origen": "manual", "campos": c}  # noqa: E731
    client.put(f"/api/tiendas/{tid}/recibos", json={"recibos": [uno(c) for c in RECIBOS]})

    r = client.put(f"/api/tiendas/{tid}/recibos", json={"recibos": [uno(RECIBOS[1])]})
    assert [x["campos"]["mes"] for x in r.json()["recibos"]] == ["2025-02"]
    assert sorted(p.name for p in carpeta.iterdir()) == ["2025-02.pdf", "notas.txt"]

    r = client.put(f"/api/tiendas/{tid}/recibos", json={"recibos": []})
    assert r.json()["recibos"] == [] and not list(carpeta.glob("*.pdf"))
    assert client.get(f"/api/tiendas/{tid}").json()["pasos"]["recibos"] is False


# ---------------------------------------------------------------- unitarios

@pytest.mark.parametrize("razon,unidad", [(1000, "MW"), (950, "MW"), (1.02, "kW"), (0.001, "desconocida"), (None, "desconocida")])
def test_unidad(razon, unidad):
    assert consumo.clasificar_unidad(razon)[0] == unidad


def test_columnas_salaverry_y_sinonimos():
    salaverry = ["Fecha", "Hora", "Tablero", "Punto de Medicion", "Potencia activa total", "Potencia reactiva total",
                 "Consumo de energía activa hacia adelante", "Consumo de energía activa hacia atras",
                 "Consumo de energía reactiva hacia adelante"]
    c = consumo.detectar_columnas(salaverry)
    assert c["potencia"] == "Potencia activa total"  # no la reactiva
    assert c["energia"] == "Consumo de energía activa hacia adelante"  # no la de "atras"
    assert consumo.faltantes(c) == []
    assert consumo.faltantes(consumo.detectar_columnas(["fecha", "medidor", "kw"])) == ["tablero", "energia", "fecha_hora"]


@pytest.mark.parametrize("nombre,cat", [
    ("Chiller 2", "climatizacion"), ("Tablero TD-A3 (Alumbrado Tercer Piso)", "iluminacion"),
    ("TF-BAHP", "agua"), ("TF-VM", "ventilacion"), ("Llave General TGE-TR1", "emergencia"), ("Caja", None)])
def test_categoria(nombre, cat):
    assert M.categoria_sugerida(nombre) == cat


def test_general_mixto_baja_a_categorizados():
    nodos = [
        {"id": "R", "padre": None, "punto": None, "categoria": None},
        {"id": "G", "padre": "R", "punto": "g", "categoria": None},        # general mixto
        {"id": "AA", "padre": "G", "punto": "aa", "categoria": "climatizacion"},
        {"id": "L", "padre": "G", "punto": "l", "categoria": "iluminacion"},
        {"id": "E", "padre": "R", "punto": "e", "categoria": "emergencia"},  # general de una sola categoria
        {"id": "X", "padre": "R", "punto": "x", "categoria": None},        # mixto sin hijos: "Otros"
        {"id": "X1", "padre": "E", "punto": "x1", "categoria": "iluminacion"},  # no se cuenta dos veces
    ]
    assert {n["id"] for n in M.medidores_por_categoria(nodos)} == {"AA", "L", "E", "X"}
    assert {n["id"] for n in M.medidores_alto_nivel(nodos)} == {"G", "E", "X"}


def test_normalizar_ia_convierte_unidades():
    from motor import recibos as R
    c = R.normalizar_ia({
        "mes": "2026-09", "total_usd": "39,209.65", "total_pen": "57354.45", "energia_activa_kwh": 213570,
        "precio_energia_unitario": "0.4463", "unidad_precio_energia": "PEN/kWh",
        "cargos_por_kw_punta": [{"precio_por_kw": 6.48, "moneda": "USD"}, {"precio_por_kw": "50.75", "moneda": "PEN"}],
        "reactiva_importe": "976.12", "moneda_reactiva": "PEN", "fecha_hora_demanda_punta": "15/09/2026 19:00",
    }, tc=3.5)
    assert c["total_soles"] == round(39209.65 * 3.5 + 57354.45, 2)
    assert c["energia_total_mwh"] == 213.57
    assert c["precio_energia_usd_mwh"] == round(0.4463 * 1000 / 3.5, 2)  # S//kWh -> US$/MWh
    assert c["costo_potencia_soles_kw"] == round(6.48 * 3.5 + 50.75, 4)
    assert c["demanda_coincidente_fecha"] == "15/09/2026 19:00"
    assert R.normalizar_ia({"mes": "setiembre 2026"}, 3.5)["mes"] is None  # formato invalido -> a mano


def test_excluir_reconecta_hijos():
    mapa = {"nodos": [
        {"id": "R", "padre": None, "incluir": True}, {"id": "A", "padre": "R", "incluir": False},
        {"id": "B", "padre": "A", "incluir": True}]}
    ef = {n["id"]: n for n in M.efectivos(mapa)}
    assert set(ef) == {"R", "B"} and ef["B"]["padre"] == "R"
