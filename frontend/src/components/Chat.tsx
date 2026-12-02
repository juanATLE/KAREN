import { useState } from "react";
import { TIENDA_DEMO, getTiendaActual, post } from "../api";
import type { ChatResponse } from "../types";
import { IconChat, IconEnviar, IconKaren } from "../icons";
import { MockBadge } from "./EstadoVista";

// En la demo se mantiene la pregunta exacta que tiene respuesta de respaldo
// (mocks/chat_respaldo.json) para cuando no hay LLM configurado.
const sugeridas = () => [
  "¿Dónde estoy perdiendo plata?",
  getTiendaActual() === TIENDA_DEMO ? "Explícame mi recibo de setiembre" : "Explícame mi último recibo",
  "¿Qué es la hora punta?",
  "¿Qué es la energía reactiva?",
];

interface Mensaje {
  rol: "usuario" | "agente";
  texto: string;
  mock?: boolean;
}

export function Chat() {
  const [mensajes, setMensajes] = useState<Mensaje[]>([]);
  const [texto, setTexto] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function enviar(mensaje: string) {
    if (!mensaje.trim() || enviando) return;
    setEnviando(true);
    setMensajes((m) => [...m, { rol: "usuario", texto: mensaje }]);
    setTexto("");
    try {
      const historial = mensajes.map((m) => ({ rol: m.rol, texto: m.texto }));
      const r = await post<ChatResponse>("/chat", { mensaje, historial, tienda: getTiendaActual() });
      setMensajes((m) => [...m, { rol: "agente", texto: r.respuesta, mock: r.mock }]);
    } catch {
      setMensajes((m) => [...m, { rol: "agente", texto: "No pudimos responder, reintenta." }]);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <aside className="chat-panel">
      <h3>
        <IconChat /> Pregúntale a KAREN
      </h3>

      {mensajes.length === 0 && (
        <p className="chat-bienvenida">
          <IconKaren /> Soy KAREN. Puedo explicarte tu recibo, qué significa cada gráfico, dónde ahorrar o cómo
          funciona el mercado eléctrico. Prueba una pregunta o escribe la tuya.
        </p>
      )}

      <div className="chat-sugeridas">
        {sugeridas().map((s) => (
          <button key={s} className="button-secundario" onClick={() => enviar(s)} disabled={enviando}>
            {s}
          </button>
        ))}
      </div>
      <div className="chat-mensajes">
        {mensajes.map((m, i) => (
          <p key={i} className={`chat-mensaje chat-mensaje-${m.rol}`}>
            {m.rol === "agente" && <MockBadge mock={!!m.mock} />}
            {m.texto}
          </p>
        ))}
        {enviando && <p className="chat-mensaje chat-mensaje-agente chat-pensando">Pensando…</p>}
      </div>
      <form
        className="chat-form"
        onSubmit={(e) => {
          e.preventDefault();
          enviar(texto);
        }}
      >
        <input
          value={texto}
          onChange={(e) => setTexto(e.target.value)}
          placeholder="Escribe tu pregunta..."
          disabled={enviando}
        />
        <button type="submit" disabled={enviando} aria-label="Enviar">
          <IconEnviar />
        </button>
      </form>
    </aside>
  );
}
