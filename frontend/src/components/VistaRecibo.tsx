import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { post } from "../api";
import { useApi } from "../useApi";
import type { ReciboDetalle, RecibosResponse, SimularRequest, SimularResponse } from "../types";
import { Cargando, ErrorVista, MockBadge, Vacio } from "./EstadoVista";
import { LecturaExperta } from "./LecturaExperta";
import { lecturaPrecio, lecturaTotalMensual, nombreMes } from "../lecturas";

const mesCorto = (m: string) => nombreMes(m).slice(0, 3);
const soles = (n: number) => `S/ ${n.toLocaleString("es-PE", { maximumFractionDigits: 0 })}`;
const mil = (n: number) => `S/ ${(n / 1000).toLocaleString("es-PE", { maximumFractionDigits: 1 })} mil`;

const ACCIONES: { accion: SimularRequest["accion"]; etiqueta: string }[] = [
  { accion: "reducir_pico_19h", etiqueta: "Bajar el aire a las 7 pm" },
  { accion: "apagar_noche", etiqueta: "Apagar luces de noche" },
  { accion: "instalar_condensadores", etiqueta: "Arreglar condensadores" },
];

function Simulador() {
  const [resultado, setResultado] = useState<SimularResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState<string | null>(null);

  async function simular(accion: SimularRequest["accion"]) {
    setCargando(accion);
    setError(null);
    try {
      setResultado(await post<SimularResponse>("/simular", { accion }));
    } catch {
      setResultado(null);
      setError("Esta tienda no tiene datos para simular esa acción.");
    } finally {
      setCargando(null);
    }
  }

  return (
    <div className="card simulador">
      <h3>¿Y si...?</h3>
      <div className="simulador-botones">
        {ACCIONES.map((a) => (
          <button key={a.accion} className="chat-chip" disabled={cargando === a.accion} onClick={() => simular(a.accion)}>
            {cargando === a.accion ? "Calculando…" : a.etiqueta}
          </button>
        ))}
      </div>
      {resultado && (
        <p className="simulador-resultado">
          <MockBadge mock={resultado.mock} />
          <strong>{soles(resultado.ahorro_mensual_soles)} al mes.</strong> {resultado.explicacion}
        </p>
      )}
      {error && <p className="simulador-resultado">{error}</p>}
    </div>
  );
}

function Detalle({ datos, anterior }: { datos: ReciboDetalle; anterior?: number }) {
  const max = Math.max(...datos.cargos.map((c) => c.monto_soles), 1);
  const controlable = datos.cargos.filter((c) => c.controlable).reduce((s, c) => s + c.monto_soles, 0);
  const delta = anterior ? ((datos.total_soles - anterior) / anterior) * 100 : null;

  return (
    <div className="card recibo-mes">
      <div className="recibo-mes-cabecera">
        <div>
          <span className="recibo-mes-nombre">
            {nombreMes(datos.mes)} {datos.mes.slice(0, 4)} <MockBadge mock={datos.mock} />
          </span>
          <strong className="recibo-mes-total">{soles(datos.total_soles)}</strong>
          {delta != null && (
            <span className={`recibo-delta ${delta > 0 ? "sube" : "baja"}`}>
              {delta > 0 ? "▲" : "▼"} {Math.abs(delta).toFixed(0)}% vs. el mes anterior
            </span>
          )}
        </div>
        <div className="recibo-controlable">
          <span>Lo que puedes controlar</span>
          <strong>{soles(controlable)}</strong>
          <small>{((controlable / datos.total_soles) * 100).toFixed(0)}% del recibo</small>
        </div>
      </div>

      <ul className="recibo-cargos">
        {datos.cargos.map((c) => (
          <li key={c.concepto} className={c.controlable ? "controlable" : "fijo"} title={c.concepto}>
            <span className="recibo-cargo-nombre">
              {c.concepto_simple}
              <small>{c.controlable ? "puedes bajarlo" : "fijo / de ley"}</small>
            </span>
            <span className="recibo-cargo-barra" aria-hidden>
              <i style={{ width: `${Math.max(1.5, (c.monto_soles / max) * 100)}%` }} />
            </span>
            <strong>{soles(c.monto_soles)}</strong>
            <span className="recibo-cargo-pct">{((c.monto_soles / datos.total_soles) * 100).toFixed(0)}%</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function VistaRecibo() {
  const recibos = useApi<RecibosResponse>("/recibos");
  const [mesElegido, setMesElegido] = useState<string | null>(null);
  const ultimoMes = recibos.tipo === "listo" ? recibos.datos.meses.at(-1)?.mes ?? null : null;
  const mes = mesElegido ?? ultimoMes;
  const detalle = useApi<ReciboDetalle>(mes ? `/recibos/${mes}` : null);

  if (recibos.tipo === "cargando") return <Cargando />;
  if (recibos.tipo === "error") return <ErrorVista mensaje={recibos.mensaje} />;
  if (recibos.datos.meses.length === 0) return <Vacio />;

  const meses = recibos.datos.meses;
  const i = meses.findIndex((m) => m.mes === mes);
  const anterior = i > 0 ? meses[i - 1].total_soles : undefined;

  return (
    <section className="recibo">
      <header className="recibo-header">
        <h2>
          Tu recibo explicado <MockBadge mock={recibos.datos.mock} />
        </h2>
        <span>Elige un mes</span>
      </header>

      <div className="recibo-meses" role="tablist" aria-label="Mes del recibo">
        {meses.map((m) => (
          <button
            key={m.mes}
            role="tab"
            aria-selected={m.mes === mes}
            className={m.mes === mes ? "activo" : undefined}
            onClick={() => setMesElegido(m.mes)}
          >
            <span>{mesCorto(m.mes)}</span>
            <strong>{mil(m.total_soles)}</strong>
          </button>
        ))}
      </div>

      {detalle.tipo === "cargando" && <Cargando />}
      {detalle.tipo === "error" && <ErrorVista mensaje="No encontramos el detalle de ese mes." />}
      {detalle.tipo === "listo" && <Detalle datos={detalle.datos} anterior={anterior} />}

      <div className="recibo-charts">
        <div className="card">
          <p className="evidencia-titulo">Total mensual (S/) · toca una barra para ver ese mes</p>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={meses} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--gridline)" />
              <XAxis dataKey="mes" tickFormatter={mesCorto} stroke="var(--axis)" tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
              <YAxis
                stroke="var(--axis)"
                tick={{ fill: "var(--text-muted)", fontSize: 12 }}
                width={48}
                tickFormatter={(v: number) => `${Math.round(v / 1000)}k`}
              />
              <Tooltip
                formatter={(v) => soles(Number(v))}
                labelFormatter={(l) => nombreMes(String(l))}
                contentStyle={{ background: "var(--surface-1)", border: "1px solid var(--border)" }}
              />
              <Bar
                dataKey="total_soles"
                name="Total"
                radius={[4, 4, 0, 0]}
                isAnimationActive={false}
                cursor="pointer"
                onClick={(d: { payload?: { mes?: string } }) => d.payload?.mes && setMesElegido(d.payload.mes)}
              >
                {meses.map((m) => (
                  <Cell key={m.mes} fill={m.mes === mes ? "var(--brand)" : "color-mix(in srgb, var(--brand) 35%, transparent)"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
          <LecturaExperta compacta lectura={lecturaTotalMensual(meses)} />
        </div>
        <div className="card">
          <p className="evidencia-titulo">Precio de la energía (US$/MWh)</p>
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={meses} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--gridline)" />
              <XAxis dataKey="mes" tickFormatter={mesCorto} stroke="var(--axis)" tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
              <YAxis stroke="var(--axis)" tick={{ fill: "var(--text-muted)", fontSize: 12 }} width={48} />
              <Tooltip
                labelFormatter={(l) => nombreMes(String(l))}
                contentStyle={{ background: "var(--surface-1)", border: "1px solid var(--border)" }}
              />
              <Line
                type="monotone"
                dataKey="precio_energia_usd_mwh"
                name="Precio"
                stroke="var(--series-2)"
                strokeWidth={2}
                dot={{ r: 4 }}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
          <LecturaExperta
            compacta
            lectura={lecturaPrecio(
              meses.map((m) => m.mes),
              meses.map((m) => m.precio_energia_usd_mwh),
            )}
          />
        </div>
      </div>

      <Simulador />
    </section>
  );
}
