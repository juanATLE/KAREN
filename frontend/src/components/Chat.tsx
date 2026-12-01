import { useState } from "react";
import { post } from "../api";
import type { ChatResponse } from "../types";
import { MockBadge } from "./EstadoVista";

const SUGERIDAS = [
  "¿Dónde estoy perdiendo plata?",
  "Explícame mi recibo de setiembre",
  "¿Qué hago primero?",
  "¿Por qué pagué más en julio?",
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
      const r = await post<ChatResponse>("/chat", { mensaje, historial });
      setMensajes((m) => [...m, { rol: "agente", texto: r.respuesta, mock: r.mock }]);
    } catch {
      setMensajes((m) => [...m, { rol: "agente", texto: "No pudimos responder, reintenta." }]);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <aside className="chat-panel">
      <h3>Pregúntale al asesor</h3>
      <div className="chat-sugeridas">
        {SUGERIDAS.map((s) => (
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
        {enviando && <p className="chat-mensaje chat-mensaje-agente">Pensando…</p>}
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
        <button type="submit" disabled={enviando}>Enviar</button>
      </form>
    </aside>
  );
}
