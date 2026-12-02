import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Evidencia as EvidenciaT } from "../types";
import { nombreMes } from "../lecturas";

const SERIES_COLORS = ["var(--series-1)", "var(--series-2)", "var(--series-3)"];

export function EvidenciaChart({ evidencia }: { evidencia: EvidenciaT }) {
  const datos = evidencia.eje_x.map((x, i) => {
    const fila: Record<string, string | number | null> = { x: nombreMes(x).slice(0, 3) };
    evidencia.series.forEach((s) => {
      fila[s.nombre] = s.valores[i] ?? null;
    });
    return fila;
  });

  const resaltar = new Set(evidencia.resaltar ?? []);
  const multiSerie = evidencia.series.length > 1;

  return (
    <div className="evidencia">
      <div className="evidencia-titulo">
        {evidencia.titulo}
        {evidencia.unidad ? <span className="evidencia-unidad"> ({evidencia.unidad})</span> : null}
      </div>
      <ResponsiveContainer width="100%" height={220}>
        {evidencia.tipo_grafico === "linea" ? (
          <LineChart data={datos} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--gridline)" />
            <XAxis dataKey="x" stroke="var(--axis)" tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
            <YAxis stroke="var(--axis)" tick={{ fill: "var(--text-muted)", fontSize: 12 }} width={44} />
            <Tooltip contentStyle={{ background: "var(--surface-1)", border: "1px solid var(--border)" }} />
            {multiSerie && <Legend wrapperStyle={{ fontSize: 12, color: "var(--text-secondary)" }} />}
            {evidencia.series.map((s, i) => (
              <Line
                key={s.nombre}
                type="monotone"
                dataKey={s.nombre}
                stroke={SERIES_COLORS[i % SERIES_COLORS.length]}
                strokeWidth={2}
                dot={{ r: 3 }}
              />
            ))}
          </LineChart>
        ) : (
          <BarChart data={datos} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--gridline)" />
            <XAxis dataKey="x" stroke="var(--axis)" tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
            <YAxis stroke="var(--axis)" tick={{ fill: "var(--text-muted)", fontSize: 12 }} width={44} />
            <Tooltip contentStyle={{ background: "var(--surface-1)", border: "1px solid var(--border)" }} />
            {multiSerie && <Legend wrapperStyle={{ fontSize: 12, color: "var(--text-secondary)" }} />}
            {evidencia.series.map((s, i) => (
              <Bar
                key={s.nombre}
                dataKey={s.nombre}
                stackId={evidencia.tipo_grafico === "barras_apiladas" ? "a" : undefined}
                fill={SERIES_COLORS[i % SERIES_COLORS.length]}
                radius={[3, 3, 0, 0]}
                isAnimationActive={false}
              />
            ))}
          </BarChart>
        )}
      </ResponsiveContainer>
      {resaltar.size > 0 && (
        <p className="evidencia-nota">Mes a mirar: {[...resaltar].map(nombreMes).join(", ")}</p>
      )}
    </div>
  );
}
