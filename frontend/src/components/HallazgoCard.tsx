import { useState } from "react";
import type { Hallazgo } from "../types";
import { SeveridadBadge } from "./Badge";
import { EvidenciaChart } from "./Evidencia";

const CONFIANZA_TEXTO: Record<string, string> = {
  alta: "Dato directo del recibo",
  media: "Cruce de recibo y consumo medido",
  baja: "Depende de supuestos por confirmar",
};

function formatSoles(n: number) {
  return `S/ ${n.toLocaleString("es-PE", { maximumFractionDigits: 0 })}`;
}

export function HallazgoCard({ hallazgo }: { hallazgo: Hallazgo }) {
  const [abierto, setAbierto] = useState(false);
  const ahorro = hallazgo.ahorro_anual_soles;

  return (
    <article className="card hallazgo-card">
      <div className="hallazgo-header">
        <SeveridadBadge severidad={hallazgo.severidad} />
        <h3>{hallazgo.titulo}</h3>
      </div>

      {ahorro ? (
        <p className="hallazgo-ahorro">
          Ahorro estimado: <strong>{formatSoles(ahorro.min)}–{formatSoles(ahorro.max)}</strong> al año
        </p>
      ) : (
        <p className="hallazgo-ahorro hallazgo-ahorro-contexto">
          {hallazgo.tipo === "riesgo" ? "Riesgo, sin ahorro directo" : "Contexto, sin ahorro directo"}
        </p>
      )}

      <p className="hallazgo-explicacion">{hallazgo.explicacion_simple}</p>

      <p className="hallazgo-accion">
        <strong>{hallazgo.accion.que}</strong>
        <br />
        <span className="hallazgo-responsable">
          {hallazgo.accion.responsable}
          {hallazgo.accion.plazo ? ` · ${hallazgo.accion.plazo}` : ""}
        </span>
      </p>

      <button className="link-button" onClick={() => setAbierto((v) => !v)}>
        {abierto ? "Ocultar" : "Ver por qué"}
      </button>

      {abierto && (
        <div className="hallazgo-detalle">
          <EvidenciaChart evidencia={hallazgo.evidencia} />
          <p className="hallazgo-confianza">
            Confianza: <strong>{hallazgo.confianza}</strong> — {CONFIANZA_TEXTO[hallazgo.confianza]}
          </p>
          {hallazgo.supuestos.length > 0 && (
            <ul className="hallazgo-supuestos">
              {hallazgo.supuestos.map((s) => (
                <li key={s}>{s}</li>
              ))}
            </ul>
          )}
        </div>
      )}
    </article>
  );
}
