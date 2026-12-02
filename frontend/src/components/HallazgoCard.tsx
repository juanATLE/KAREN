import { useState } from "react";
import type { Hallazgo } from "../types";
import { IconCategoria } from "../icons";
import { SeveridadBadge } from "./Badge";
import { EvidenciaChart } from "./Evidencia";
import { LecturaExperta } from "./LecturaExperta";
import { lecturaHallazgo } from "../lecturas";

const CONFIANZA_TEXTO: Record<string, string> = {
  alta: "dato directo del recibo",
  media: "cruce de recibo y consumo medido",
  baja: "depende de supuestos por confirmar",
};

const soles = (n: number) => `S/ ${n.toLocaleString("es-PE", { maximumFractionDigits: 0 })}`;
const mil = (n: number) => Math.round(n / 1000).toLocaleString("es-PE");

/**
 * Una prioridad = una fila compacta (qué es, qué hacer, cuánto ahorra).
 * Todo lo demás (explicación, gráfico, lectura técnica, supuestos) se despliega al hacer clic.
 * `escala` = el mayor ahorro máximo de la lista, para que las barras sean comparables.
 */
export function HallazgoCard({ hallazgo, rank, escala }: { hallazgo: Hallazgo; rank: number; escala: number }) {
  const [abierto, setAbierto] = useState(false);
  const ahorro = hallazgo.ahorro_anual_soles;
  const pct = (n: number) => `${Math.max(2, (n / escala) * 100)}%`;

  return (
    <li className={`prioridad sev-${hallazgo.severidad}${abierto ? " abierta" : ""}${rank === 1 ? " primera" : ""}`}>
      <button className="prioridad-fila" onClick={() => setAbierto((v) => !v)} aria-expanded={abierto}>
        <span className="prioridad-num">{rank}</span>
        <span className="prioridad-icono">
          <IconCategoria categoria={hallazgo.categoria} />
        </span>
        <span className="prioridad-texto">
          <strong>{hallazgo.titulo}</strong>
          <small>
            <SeveridadBadge severidad={hallazgo.severidad} />
            <span className="prioridad-accion">{hallazgo.accion.que}</span>
          </small>
        </span>
        {ahorro ? (
          <span className="prioridad-ahorro" title={`Entre ${soles(ahorro.min)} y ${soles(ahorro.max)} al año`}>
            <b>
              S/ {mil(ahorro.min)}–{mil(ahorro.max)} mil
            </b>
            <span className="prioridad-barra" aria-hidden>
              <i className="rango" style={{ width: pct(ahorro.max) }} />
              <i style={{ width: pct(ahorro.min) }} />
            </span>
          </span>
        ) : (
          <span className="prioridad-ahorro sin-monto">{hallazgo.tipo === "riesgo" ? "Riesgo" : "Contexto"}</span>
        )}
        <span className="prioridad-chevron" aria-hidden />
      </button>

      {abierto && (
        <div className="prioridad-detalle">
          <p className="prioridad-explicacion">{hallazgo.explicacion_simple}</p>
          <div className="prioridad-hacer">
            <span>Qué hacer</span>
            <p>{hallazgo.accion.que}</p>
            <small>
              {hallazgo.accion.responsable}
              {hallazgo.accion.plazo ? ` · ${hallazgo.accion.plazo}` : ""}
            </small>
          </div>
          <EvidenciaChart evidencia={hallazgo.evidencia} />
          <LecturaExperta lectura={lecturaHallazgo(hallazgo.categoria, hallazgo.evidencia)} />
          <details className="prioridad-supuestos">
            <summary>
              Confianza {hallazgo.confianza} · {CONFIANZA_TEXTO[hallazgo.confianza]}
            </summary>
            {hallazgo.supuestos.length > 0 && (
              <ul>
                {hallazgo.supuestos.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ul>
            )}
          </details>
        </div>
      )}
    </li>
  );
}
