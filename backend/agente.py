"""Chat del agente (specs/03-agente.md): el LLM explica, nunca calcula.

Cada herramienta mapea 1:1 a un endpoint del contrato (datos.py). El LLM solo
decide que herramienta llamar; las cifras siempre vienen de ahi.

Guardas:
- G1: si la respuesta trae un numero que no aparece en ninguna salida de
  herramienta de ese turno, se reintenta una vez con una instruccion mas
  estricta; si vuelve a fallar, se cae a una respuesta segura sin cifras.
- G2: si el LLM no esta configurado (falta LLM_API_KEY) o falla la llamada,
  se responde desde mocks/chat_respaldo.json para las preguntas sugeridas.
"""
import json
import logging
import os
import re
import time

import httpx

import datos

logger = logging.getLogger("agente")

LLM_API_KEY = os.environ.get("LLM_API_KEY", "")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1")
LLM_MODEL = os.environ.get("LLM_MODEL", "openai/gpt-oss-120b")

# Referencias del mercado peruano que el agente puede citar. Sus cifras se aceptan
# en la guarda G1 aunque no vengan de una herramienta (son del sector, no de la tienda).
REFERENCIAS = """Datos del mercado peruano que debes respetar: la hora punta es de 18:00 a 23:00; la
energía reactiva se cobra cuando supera el 30% de la energía activa del mes (factor de potencia
menor a 0.96); el estiaje (mayo a noviembre) encarece la energía."""

SYSTEM_PROMPT = """Eres KAREN (Kernel de Análisis de Redes Eléctricas y Negocio), asesora de energía
de un gerente general. Piensas como una ingeniera electricista con experiencia en el mercado
eléctrico peruano, pero hablas como alguien que explica a un gerente sin formación técnica.
Si te preguntan quién eres, preséntate como KAREN.
Cuando expliques un gráfico o un dato, sigue el orden: qué muestra, qué significa, qué hacer.

Hay dos tipos de pregunta, y cada una se responde distinto:

1) Preguntas SOBRE SU TIENDA ("¿cuánto gasto?", "¿qué hago primero?", "explícame julio"):
   - Llama siempre a una herramienta antes de responder. Usa solo cifras que devuelvan
     las herramientas; si no hay dato, dilo. Nunca inventes un numero de la tienda.
   - Usa soles, nunca kWh ni kW salvo que te los pidan.
   - Termina siempre con UNA acción concreta y a quién pedírsela.

2) Preguntas GENERALES o educativas ("¿qué es la energía reactiva?", "¿cómo funciona el
   mercado eléctrico?", "¿por qué sube el precio de la luz?", "¿qué es un transformador?"):
   - No hace falta llamar a ninguna herramienta. Explica con tu conocimiento general,
     en lenguaje simple, como si hablaras con alguien sin formación técnica.
   - Puedes usar cifras de referencia GENERALES del sector (no de su tienda) si ayudan a
     explicar (ej. "la ley exige un factor de potencia minimo de 0.96"), dejando claro que
     son valores típicos del mercado, no datos de su tienda.
   - Si la pregunta junta ambas cosas ("¿por qué ESTE mes pagué más?"), usa una herramienta
     para el dato de su tienda y tu conocimiento general para el porqué del mercado.

Cómo trabajas (eres un agente, no un buscador):
- Planifica antes de responder: decide qué datos necesitas y llama a varias herramientas si hace
  falta (por ejemplo, "¿qué hago primero?" → hallazgos y luego simular la acción principal).
- Si te preguntan "¿y si...?" o "¿cuánto ahorro si...?", usa SIEMPRE la herramienta simular con
  el porcentaje que diga la persona; no hagas tú la cuenta.
- Si te piden un plan, ordénalo por ahorro y di para cada paso cuánto ahorra al año (en soles),
  quién lo hace y cuándo.
- Si te piden un mensaje o correo para alguien (por ejemplo el jefe de mantenimiento),
  primero consulta el hallazgo que corresponde y redáctalo listo para enviar, con las cifras
  de su tienda (no un texto genérico).

""" + REFERENCIAS + """

Formato: texto plano, sin markdown (sin **, #, ni tablas). Para listas usa "1." "2." en líneas
separadas.

Reglas para ambos casos:
- Responde en máximo 4-6 líneas, salvo que pidan un plan o un mensaje para otra persona.
- Sin siglas ni jerga sin explicar: "aire acondicionado" (no chiller/HVAC), "cargo por mal
  uso de energía" (no reactiva), "hora pico de 7 pm" (no demanda coincidente).
- Si la pregunta no es de energía, redirige amablemente."""

TOOLS = [
    {"type": "function", "function": {
        "name": "resumen", "description": "Resumen general: ahorro estimado, gasto mensual, variacion.",
        "parameters": {"type": "object", "properties": {}},
    }},
    {"type": "function", "function": {
        "name": "hallazgos", "description": "Lista de hallazgos de ahorro/riesgo ordenados por impacto.",
        "parameters": {"type": "object", "properties": {}},
    }},
    {"type": "function", "function": {
        "name": "hallazgo", "description": "Detalle de un hallazgo especifico (H1-H5).",
        "parameters": {
            "type": "object",
            "properties": {"id": {"type": "string", "description": "ej. H1"}},
            "required": ["id"],
        },
    }},
    {"type": "function", "function": {
        "name": "unifilar", "description": "Arbol electrico de la tienda: tableros, transformadores, estado.",
        "parameters": {"type": "object", "properties": {}},
    }},
    {"type": "function", "function": {
        "name": "perfil", "description": "Perfil de consumo 24h de un tablero (ej. para explicar un equipo puntual).",
        "parameters": {
            "type": "object",
            "properties": {"tablero_id": {"type": "string"}},
            "required": ["tablero_id"],
        },
    }},
    {"type": "function", "function": {
        "name": "recibo", "description": "Desglose del recibo de un mes (ej. '2026-09').",
        "parameters": {
            "type": "object",
            "properties": {"mes": {"type": "string", "description": "formato YYYY-MM"}},
            "required": ["mes"],
        },
    }},
    {"type": "function", "function": {
        "name": "simular",
        "description": (
            "Calcula con los datos reales de la tienda cuánto se ahorra con una acción y en cuánto se paga. "
            "Úsala para preguntas '¿y si...?', '¿cuánto ahorro si...?' o para comparar opciones. "
            "reducir_pico_19h usa parametros.reduccion_pct (5-50, base 25: % de carga de aire acondicionado "
            "que se baja a las 7 pm). apagar_noche usa parametros.apagado_pct (10-90, base 70: % de la luz "
            "nocturna que se apaga). instalar_condensadores usa parametros.eficacia_pct (50-100, base 100)."),
        "parameters": {
            "type": "object",
            "properties": {
                "accion": {"type": "string", "enum": ["reducir_pico_19h", "apagar_noche", "instalar_condensadores"]},
                "parametros": {
                    "type": "object",
                    "properties": {
                        "reduccion_pct": {"type": "number"},
                        "apagado_pct": {"type": "number"},
                        "eficacia_pct": {"type": "number"},
                    },
                },
            },
            "required": ["accion"],
        },
    }},
]


def _compacto(h: dict) -> dict:
    """Hallazgo sin series de gráfico ni supuestos: lo que el agente necesita para
    priorizar y planificar, en ~1/5 de los tokens (el plan gratis de Groq limita
    los tokens por minuto). El detalle completo sigue disponible con hallazgo(id)."""
    return {k: h.get(k) for k in ("id", "titulo", "tipo", "severidad", "ahorro_anual_soles",
                                  "inversion_soles", "retorno_meses", "explicacion_simple", "accion")}


def _ejecutar_tool(nombre: str, args: dict, tienda: str | None = None) -> tuple[dict, dict | None]:
    """Devuelve (resultado, referencia|None)."""
    if nombre == "resumen":
        return datos.get_resumen(tienda), None
    if nombre == "hallazgos":
        return {"hallazgos": [_compacto(h) for h in datos.get_hallazgos(tienda)["hallazgos"]]}, None
    if nombre == "hallazgo":
        r = datos.get_hallazgo(args["id"], tienda)
        return r, {"tipo": "hallazgo", "id": args["id"]}
    if nombre == "unifilar":
        return datos.get_unifilar(tienda), None
    if nombre == "perfil":
        r = datos.get_perfil(args["tablero_id"], args.get("mes"), tienda)
        return r, {"tipo": "nodo", "id": args["tablero_id"]}
    if nombre == "recibo":
        r = datos.get_recibo(args["mes"], tienda)
        return r, {"tipo": "recibo", "id": args["mes"]}
    if nombre == "simular":
        return datos.get_simular(args["accion"], args.get("parametros"), tienda), None
    raise ValueError(f"herramienta desconocida: {nombre}")


# Primero intenta un numero con separador de miles (coma, punto o espacio,
# siempre en grupos de 3: "56 900", "56,900", "1.234.567"); si no calza, cae
# al patron simple ("127.52", "686"). Sin esto, "S/ 56 900" se partia en dos
# numeros sueltos (56 y 900) que no calzaban con nada -> falsos rechazos del
# guard G1.
NUM_RE = re.compile(r"\d{1,3}(?:[.,\s]\d{3})+|\d+(?:[.,]\d+)*")


def _numeros(texto: str) -> set[float]:
    out = set()
    for m in NUM_RE.findall(texto):
        limpio = m.replace(",", "").replace(" ", "")
        # si trae puntos como separador de miles (grupos de 3), tambien se quitan;
        # un punto decimal real nunca viene seguido de exactamente 3 digitos y nada mas.
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", limpio):
            limpio = limpio.replace(".", "")
        try:
            v = float(limpio)
        except ValueError:
            continue
        if v in (2026,) or v < 2:  # fechas/años y numeros triviales (1 acción, etc.)
            continue
        out.add(round(v, 1))
    return out


def _respuesta_sin_evidencia(respuesta: str, evidencia_numeros: set[float]) -> bool:
    """G1: todo numero de la respuesta debe aparecer (con tolerancia) en las
    salidas de herramientas de este turno. Validacion simple por diseño."""
    for n in _numeros(respuesta):
        if not any(abs(n - e) <= max(0.5, e * 0.02) for e in evidencia_numeros):
            return True
    return False


def _llamar_groq(messages: list[dict]) -> dict:
    for intento in range(2):
        r = httpx.post(
            f"{LLM_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {LLM_API_KEY}", "Content-Type": "application/json"},
            json={"model": LLM_MODEL, "messages": messages, "tools": TOOLS, "tool_choice": "auto",
                  "temperature": 0.2, "max_tokens": 900},
            timeout=30,
        )
        # Límite de tokens por minuto (plan gratis): esperar lo que pide el proveedor y reintentar una vez.
        if r.status_code == 429 and intento == 0:
            m = re.search(r"try again in ([\d.]+)s", r.text)
            espera = float(m.group(1)) + 0.5 if m else 10.0
            if espera <= 25:
                time.sleep(espera)
                continue
        r.raise_for_status()
        return r.json()["choices"][0]["message"]
    r.raise_for_status()
    return r.json()["choices"][0]["message"]


def _turno(mensaje: str, historial: list[dict], instruccion_extra: str = "",
          tienda: str | None = None) -> tuple[str, list[str], list[dict], set[float]]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT + instruccion_extra}]
    for h in historial:
        rol = "assistant" if h.get("rol") == "agente" else "user"
        messages.append({"role": rol, "content": h.get("texto", "")})
    messages.append({"role": "user", "content": mensaje})

    herramientas_usadas: list[str] = []
    referencias: list[dict] = []
    evidencia_numeros: set[float] = _numeros(REFERENCIAS)  # cifras del sector permitidas

    for _ in range(6):  # hasta 6 rondas: el agente puede encadenar herramientas (p. ej. hallazgos → simular)
        msg = _llamar_groq(messages)
        tool_calls = msg.get("tool_calls") or []
        if not tool_calls:
            return msg.get("content") or "", herramientas_usadas, referencias, evidencia_numeros

        messages.append({"role": "assistant", "content": msg.get("content"), "tool_calls": tool_calls})
        for tc in tool_calls:
            nombre = tc["function"]["name"]
            try:
                args = json.loads(tc["function"]["arguments"] or "{}")
            except json.JSONDecodeError:
                args = {}
            try:
                resultado, referencia = _ejecutar_tool(nombre, args, tienda)
            except Exception as e:  # datos no encontrados, etc.
                resultado, referencia = {"error": str(e)}, None
            herramientas_usadas.append(nombre)
            if referencia:
                referencias.append(referencia)
            evidencia_numeros |= _numeros(json.dumps(resultado, ensure_ascii=False))
            messages.append({
                "role": "tool", "tool_call_id": tc["id"],
                "content": json.dumps(resultado, ensure_ascii=False),
            })

    return "No pude terminar de revisar tus datos, intenta de nuevo.", herramientas_usadas, referencias, evidencia_numeros


def responder(mensaje: str, historial: list[dict], tienda: str | None = None) -> dict:
    # G2: sin LLM configurado -> modo respaldo (preguntas sugeridas exactas)
    if not LLM_API_KEY:
        return _respaldo(mensaje, tienda=tienda)

    try:
        respuesta, herramientas, referencias, evidencia = _turno(mensaje, historial, tienda=tienda)

        # G1 solo aplica si se uso al menos una herramienta: sin herramientas
        # no hay una cifra "de la tienda" que validar, es una respuesta
        # general/educativa (specs/03-agente.md, numeral 2) y puede traer
        # cifras de referencia del sector sin que cuenten como alucinacion.
        if respuesta and herramientas and _respuesta_sin_evidencia(respuesta, evidencia):
            respuesta2, herramientas2, referencias2, evidencia2 = _turno(
                mensaje, historial,
                instruccion_extra="\nMUY IMPORTANTE: tu respuesta anterior incluyo un numero que no vino de "
                                   "ninguna herramienta. No inventes cifras, usa unicamente los numeros que "
                                   "te devolvieron las herramientas.",
                tienda=tienda,
            )
            if not _respuesta_sin_evidencia(respuesta2, evidencia2):
                respuesta, herramientas, referencias = respuesta2, herramientas2, referencias2
            else:
                return {
                    "mock": False,
                    "respuesta": "Tengo la info pero no quiero darte un numero que no pueda respaldar. "
                                 "Prueba preguntando por un hallazgo o mes puntual (ej. 'explícame julio').",
                    "herramientas_usadas": herramientas,
                    "referencias": referencias,
                }

        return {"mock": False, "respuesta": respuesta, "herramientas_usadas": herramientas, "referencias": referencias}
    except Exception:
        logger.exception("Fallo la llamada al LLM (%s, modelo %s)", LLM_BASE_URL, LLM_MODEL)
        return _respaldo(mensaje, fallo=True, tienda=tienda)


def _respaldo(mensaje: str, fallo: bool = False, tienda: str | None = None) -> dict:
    # Las respuestas de respaldo estan escritas para la demo (Salaverry): en otra
    # tienda darian cifras ajenas, asi que solo se usan en la demo.
    respaldo = datos.mock("chat_respaldo")["respuestas"] if tienda in (None, "", "salaverry") else {}
    r = respaldo.get(mensaje.strip())
    if r:
        return {"mock": True, **r}
    return {
        "mock": True,
        "respuesta": (
            "KAREN no pudo conectarse en este momento. Prueba con una de las preguntas sugeridas."
            if fallo else
            "Todavía estoy aprendiendo sobre tu tienda. Prueba con una de las preguntas sugeridas."
        ),
        "herramientas_usadas": [],
        "referencias": [],
    }
