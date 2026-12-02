import { useState } from "react";
import type { Hallazgo } from "../types";
import { IconCategoria } from "../icons";
import { SeveridadBadge } from "./Badge";
import { EvidenciaChart } from "./Evidencia";
import { LecturaExperta } from "./LecturaExperta";
import { lecturaHallazgo } from "../lecturas";

const CONFIANZA_TEXTO: Record<string, string> = {
  alta: "Dato directo del recibo",
  media: "Cruce de recibo y consumo medido",
  baja: "Depende de supuestos por confirmar",
};

function formatSoles(n: number) {
  return `S/ ${n.toLocaleString("es-PE", { maximumFractionDigits: 0 })}`;
}

export function HallazgoCard({ hallazgo, destacado = false }: { hallazgo: Hallazgo; destacado?: boolean }) {
  const [abierto, setAbierto] = useState(false);
  const ahorro = hallazgo.ahorro_anual_soles;

  return (
    <article className={`card hallazgo-card hallazgo-sev-${hallazgo.severidad}${destacado ? " hallazgo-destacado" : ""}`}>
      <div className="hallazgo-icono">
        <IconCategoria categoria={hallazgo.categoria} />
      </div>

      <div className="hallazgo-cuerpo">
        <div className="hallazgo-header">
          {destacado && <span className="hallazgo-prioridad">Prioridad 1</span>}
          <SeveridadBadge severidad={hallazgo.severidad} />
        </div>
        <h3>{hallazgo.titulo}</h3>

        {ahorro ? (
          <p className="hallazgo-ahorro-chip">
            Ahorro estimado <strong>{formatSoles(ahorro.min)}–{formatSoles(ahorro.max)}</strong> al año
          </p>
        ) : (
          <p className="hallazgo-ahorro-chip hallazgo-ahorro-contexto">
            {hallazgo.tipo === "riesgo" ? "Riesgo, sin ahorro directo" : "Contexto, sin ahorro directo"}
          </p>
        )}

        <p className="hallazgo-explicacion">{hallazgo.explicacion_simple}</p>

        <div className="hallazgo-siguiente-paso">
          <span className="hallazgo-siguiente-paso-etiqueta">Siguiente paso</span>
          <p>{hallazgo.accion.que}</p>
          <span className="hallazgo-responsable">
            {hallazgo.accion.responsable}
            {hallazgo.accion.plazo ? ` · ${hallazgo.accion.plazo}` : ""}
          </span>
        </div>

        <button className="boton-ver-por-que" onClick={() => setAbierto((v) => !v)}>
          {abierto ? "Ocultar detalle" : "Ver gráfico y explicación"}
        </button>

        {abierto && (
          <div className="hallazgo-detalle">
            <EvidenciaChart evidencia={hallazgo.evidencia} />
            <LecturaExperta lectura={lecturaHallazgo(hallazgo.categoria, hallazgo.evidencia)} />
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
      </div>
    </article>
  );
}
