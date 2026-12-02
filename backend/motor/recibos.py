"""Paso 2 · Recibos: PDF -> CamposRecibo, con plantilla exacta o IA, + validaciones.

Orden: plantillas conocidas (exactas) -> IA (texto del PDF al LLM) -> manual
(campos vacios para llenar a mano). Nada se usa sin que la persona lo revise.
"""
import json
import logging
import os
import re
import statistics
from pathlib import Path

import fitz
import httpx

from .plantillas import kallpa

logger = logging.getLogger("karen.recibos")

CAMPOS = [
    "mes", "total_soles", "energia_total_mwh", "precio_energia_usd_mwh",
    "demanda_max_hfp_kw", "potencia_contratada_hfp_kw", "demanda_coincidente_kw",
    "demanda_coincidente_fecha", "costo_potencia_soles_kw", "reactiva_exceso_soles",
]
OBLIGATORIOS = ["mes", "total_soles", "energia_total_mwh"]
TEXTO = {"mes", "demanda_coincidente_fecha"}

NOMBRE_CAMPO = {
    "mes": "mes", "total_soles": "total a pagar", "energia_total_mwh": "energía del mes",
    "precio_energia_usd_mwh": "precio de la energía", "demanda_max_hfp_kw": "demanda máxima",
    "potencia_contratada_hfp_kw": "potencia contratada", "demanda_coincidente_kw": "demanda en el pico",
    "demanda_coincidente_fecha": "fecha y hora del pico", "costo_potencia_soles_kw": "costo por kW",
    "reactiva_exceso_soles": "cargo por reactiva",
}


def campos_vacios() -> dict:
    return {c: None for c in CAMPOS}


def texto_pdf(ruta: Path, max_chars: int = 15000) -> str:
    """Texto plano (para reconocer el proveedor)."""
    with fitz.open(str(ruta)) as doc:
        return "\n".join(p.get_text() for p in doc)[:max_chars]


def texto_por_filas(ruta: Path, max_chars: int = 15000) -> str:
    """Texto reconstruido por filas visuales (palabras agrupadas por altura y
    ordenadas de izquierda a derecha). El get_text() plano mezcla columnas y
    separa cada concepto de su valor; asi la IA ve 'Concepto ... valor' juntos."""
    lineas = []
    with fitz.open(str(ruta)) as doc:
        for pagina in doc:
            bandas: list[list] = []
            for w in sorted(pagina.get_text("words"), key=lambda w: w[1]):
                if bandas and abs(w[1] - bandas[-1][0]) <= 2.0:
                    bandas[-1][1].append(w)
                else:
                    bandas.append([w[1], [w]])
            for _, ws in bandas:
                lineas.append(" ".join(w[4] for w in sorted(ws, key=lambda w: w[0])))
    return "\n".join(lineas)[:max_chars]


# ----------------------------------------------------------------------------
# IA
# ----------------------------------------------------------------------------

PROMPT_IA = """Eres un extractor de datos de recibos de electricidad del Perú.
Del texto del recibo, devuelve SOLO un objeto JSON con estas claves (null si no aparece;
números sin separador de miles, con punto decimal):

{
  "mes": "AAAA-MM del periodo de consumo",
  "total_usd": "total a pagar en dólares (si el recibo tiene parte en US$)",
  "total_pen": "total a pagar en soles (si tiene parte en S/)",
  "energia_activa_kwh": "energía activa total del mes, en kWh (si está en MWh, multiplica por 1000)",
  "precio_energia_unitario": "precio unitario PROMEDIO de la energía activa (el de la línea de subtotal de energía, no el de una sola franja)",
  "unidad_precio_energia": "USD/MWh, USD/kWh, PEN/MWh o PEN/kWh",
  "demanda_maxima_kw": "demanda máxima del mes (fuera de punta si distingue), en kW",
  "potencia_contratada_kw": "potencia contratada (fuera de punta si distingue), en kW",
  "demanda_hora_punta_kw": "demanda coincidente o demanda en hora punta que se factura, en kW",
  "fecha_hora_demanda_punta": "fecha y hora de esa demanda, formato dd/mm/aaaa hh:mm",
  "cargos_por_kw_punta": [
    {"concepto": "cada cargo que se cobra por kW de potencia en hora punta: potencia de generación, peaje principal, VAD hora punta, etc.",
     "precio_por_kw": "precio unitario por kW", "moneda": "PEN o USD"}
  ],
  "reactiva_importe": "importe por exceso de energía reactiva",
  "moneda_reactiva": "PEN o USD"
}
No inventes valores. Si dudas, null."""


def _llamar_llm(texto: str, sistema: str = PROMPT_IA) -> dict:
    """LLM en modo JSON (temperatura 0). También lo usa mapa.py para clasificar medidores."""
    clave = os.environ.get("LLM_API_KEY", "")
    if not clave:
        raise RuntimeError("Sin LLM_API_KEY")
    base = os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1")
    modelo = os.environ.get("LLM_MODEL", "openai/gpt-oss-120b")
    r = httpx.post(
        f"{base}/chat/completions",
        headers={"Authorization": f"Bearer {clave}"},
        json={
            "model": modelo,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": sistema},
                {"role": "user", "content": texto},
            ],
        },
        timeout=60,
    )
    r.raise_for_status()
    contenido = r.json()["choices"][0]["message"]["content"]
    m = re.search(r"\{.*\}", contenido, re.S)
    return json.loads(m.group(0) if m else contenido)


def _num(v) -> float | None:
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(" ", "")
    # "1,234.56" -> 1234.56 ; "1.234,56" -> 1234.56 ; "1234,56" -> 1234.56
    if "," in s and "." in s:
        s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".") if len(s.split(",")[-1]) != 3 else s.replace(",", "")
    try:
        return float(re.sub(r"[^\d.\-]", "", s))
    except ValueError:
        return None


def normalizar_ia(raw: dict, tc: float) -> dict:
    """Salida cruda del LLM -> CamposRecibo (todo en S/, MWh, US$/MWh)."""
    def a_soles(valor, moneda):
        v = _num(valor)
        if v is None:
            return None
        return v * tc if str(moneda or "PEN").upper().startswith("US") else v

    c = campos_vacios()
    mes = str(raw.get("mes") or "")
    c["mes"] = mes if re.fullmatch(r"\d{4}-\d{2}", mes) else None

    total_usd, total_pen = _num(raw.get("total_usd")), _num(raw.get("total_pen"))
    if total_usd is not None or total_pen is not None:
        c["total_soles"] = round((total_usd or 0) * tc + (total_pen or 0), 2)

    kwh = _num(raw.get("energia_activa_kwh"))
    if kwh:
        c["energia_total_mwh"] = round(kwh / 1000, 4)
    precio = _num(raw.get("precio_energia_unitario"))
    if precio:
        unidad = str(raw.get("unidad_precio_energia") or "USD/MWh").upper().replace(" ", "")
        if "KWH" in unidad:
            precio *= 1000
        if unidad.startswith(("PEN", "S/", "SOL")):
            precio /= tc
        c["precio_energia_usd_mwh"] = round(precio, 2)

    c["demanda_max_hfp_kw"] = _num(raw.get("demanda_maxima_kw"))
    c["potencia_contratada_hfp_kw"] = _num(raw.get("potencia_contratada_kw"))
    c["demanda_coincidente_kw"] = _num(raw.get("demanda_hora_punta_kw"))
    fecha = str(raw.get("fecha_hora_demanda_punta") or "")
    c["demanda_coincidente_fecha"] = fecha if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4} \d{1,2}:\d{2}", fecha) else None
    # Costo por kW en punta = suma de todos los cargos unitarios por kW (como en
    # la plantilla Kallpa: potencia de generacion + peaje principal + VAD HP).
    cargos = raw.get("cargos_por_kw_punta") or []
    if isinstance(cargos, list):
        valores = [a_soles(x.get("precio_por_kw"), x.get("moneda")) for x in cargos if isinstance(x, dict)]
        valores = [v for v in valores if v]
        c["costo_potencia_soles_kw"] = round(sum(valores), 4) if valores else None
    c["reactiva_exceso_soles"] = a_soles(raw.get("reactiva_importe"), raw.get("moneda_reactiva"))
    return c


# ----------------------------------------------------------------------------
# Extraccion + validacion
# ----------------------------------------------------------------------------

def extraer(ruta: Path, tc: float) -> dict:
    """PDF -> ReciboExtraido (sin validar todavia)."""
    try:
        texto = texto_pdf(ruta)
    except Exception:
        return {"archivo": ruta.name, "origen": "manual", "campos": campos_vacios(),
                "avisos": ["No se pudo leer el PDF: complétalo a mano."], "faltantes": [], "_raw": None}

    if kallpa.reconoce(texto):
        try:
            raw = kallpa.extract_one(ruta, tc)
            return {"archivo": ruta.name, "origen": "plantilla_kallpa", "campos": kallpa.a_campos(raw, tc),
                    "avisos": [], "faltantes": [], "_raw": raw}
        except Exception:
            logger.exception("Plantilla Kallpa fallo en %s, se intenta con IA", ruta.name)

    try:
        campos = normalizar_ia(_llamar_llm(texto_por_filas(ruta)), tc)
        return {"archivo": ruta.name, "origen": "ia", "campos": campos,
                "avisos": ["Leído con IA: revisa cada valor contra el PDF."], "faltantes": [], "_raw": None}
    except Exception as e:
        logger.warning("Extraccion IA fallo en %s: %s", ruta.name, e)
        return {"archivo": ruta.name, "origen": "manual", "campos": campos_vacios(),
                "avisos": ["No pudimos leerlo automáticamente: complétalo a mano."], "faltantes": [], "_raw": None}


def validar(recibos: list[dict]) -> list[dict]:
    """Recalcula `avisos` (no bloquean) y `faltantes` (bloquean) de cada recibo.
    Conserva avisos de origen (p. ej. 'Leído con IA')."""
    totales = [r["campos"].get("total_soles") for r in recibos if r["campos"].get("total_soles")]
    mediana = statistics.median(totales) if totales else None
    meses = [r["campos"].get("mes") for r in recibos]

    for r in recibos:
        c = {k: r["campos"].get(k) for k in CAMPOS}
        for k in CAMPOS:
            if k not in TEXTO and c[k] is not None:
                c[k] = _num(c[k])
        r["campos"] = c
        avisos = [a for a in r.get("avisos", []) if a.startswith(("Leído con IA", "No pudimos", "No se pudo"))]

        faltantes = [k for k in OBLIGATORIOS if c[k] in (None, "")]
        if c["mes"] and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", str(c["mes"])):
            faltantes.append("mes")
            avisos.append("El mes debe tener formato AAAA-MM.")
        if c["mes"] and meses.count(c["mes"]) > 1:
            avisos.append(f"Hay más de un recibo para {c['mes']}.")
        for k in CAMPOS:
            if k not in TEXTO and c[k] is not None and c[k] < 0:
                avisos.append(f"El valor de {NOMBRE_CAMPO[k]} es negativo.")
        if c["demanda_max_hfp_kw"] and c["potencia_contratada_hfp_kw"] and \
                c["demanda_max_hfp_kw"] > 1.5 * c["potencia_contratada_hfp_kw"]:
            avisos.append("La demanda máxima supera en más de 50% a la contratada: revisa las unidades.")
        if c["precio_energia_usd_mwh"] is not None and not (10 <= c["precio_energia_usd_mwh"] <= 400):
            avisos.append("El precio de la energía está fuera de lo usual (10–400 US$/MWh).")
        if mediana and c["total_soles"] and len(totales) > 2 and \
                not (0.3 * mediana <= c["total_soles"] <= 3 * mediana):
            avisos.append("El total es muy distinto al de los otros meses.")
        if c["demanda_coincidente_fecha"] is None or c["costo_potencia_soles_kw"] is None:
            avisos.append("Sin fecha del pico o costo por kW: no se podrá calcular el ahorro del pico de 7 pm.")

        r["avisos"] = list(dict.fromkeys(avisos))
        r["faltantes"] = list(dict.fromkeys(faltantes))
    return recibos
