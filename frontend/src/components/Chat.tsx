import { useState } from "react";
import { TIENDA_DEMO, getTiendaActual, post } from "../api";
import type { ChatResponse } from "../types";
import { IconChat, IconEnviar, LogoKaren } from "../icons";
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
  herramientas?: string[];
}

// Lo que el agente consultó para responder: así se ve que cada cifra viene de los datos.
const HERRAMIENTA: Record<string, string> = {
  resumen: "Resumen",
  hallazgos: "Prioridades",
  hallazgo: "Hallazgo",
  unifilar: "Mapa eléctrico",
  perfil: "Consumo 24 h",
  recibo: "Recibo",
  simular: "Simulación",
};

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
      setMensajes((m) => [
        ...m,
        { rol: "agente", texto: r.respuesta, mock: r.mock, herramientas: [...new Set(r.herramientas_usadas ?? [])] },
      ]);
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
        <>
          <p className="chat-bienvenida">
            <LogoKaren size={22} /> ¿Qué quieres entender hoy?
          </p>
          <div className="chat-sugeridas">
            {sugeridas().map((s) => (
              <button key={s} className="chat-chip" onClick={() => enviar(s)} disabled={enviando}>
                {s}
              </button>
            ))}
          </div>
        </>
      )}
      <div className="chat-mensajes">
        {mensajes.map((m, i) => (
          <div key={i} className={`chat-mensaje chat-mensaje-${m.rol}`}>
            {m.rol === "agente" && <MockBadge mock={!!m.mock} />}
            {m.texto}
            {m.herramientas && m.herramientas.length > 0 && (
              <span className="chat-fuentes" title="Datos que KAREN consultó para responder">
                Revisó: {m.herramientas.map((h) => HERRAMIENTA[h] ?? h).join(" · ")}
              </span>
            )}
          </div>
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
