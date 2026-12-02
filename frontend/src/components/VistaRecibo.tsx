import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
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

function formatSoles(n: number) {
  return `S/ ${n.toLocaleString("es-PE", { maximumFractionDigits: 0 })}`;
}

const ACCIONES: { accion: SimularRequest["accion"]; etiqueta: string }[] = [
  { accion: "reducir_pico_19h", etiqueta: "Bajar la carga a las 7 pm" },
  { accion: "apagar_noche", etiqueta: "Apagar equipos de noche" },
  { accion: "instalar_condensadores", etiqueta: "Revisar/instalar condensadores" },
];

function Simulador() {
  const [resultado, setResultado] = useState<SimularResponse | null>(null);
  const [cargando, setCargando] = useState<string | null>(null);

  async function simular(accion: SimularRequest["accion"]) {
    setCargando(accion);
    try {
      setResultado(await post<SimularResponse>("/simular", { accion }));
    } catch {
      setResultado(null);
    } finally {
      setCargando(null);
    }
  }

  return (
    <div className="simulador">
      <h3>¿Y si...?</h3>
      <div className="simulador-botones">
        {ACCIONES.map((a) => (
          <button
            key={a.accion}
            className="button-secundario"
            disabled={cargando === a.accion}
            onClick={() => simular(a.accion)}
          >
            {cargando === a.accion ? "Calculando…" : a.etiqueta}
          </button>
        ))}
      </div>
      {resultado && (
        <p className="simulador-resultado">
          <MockBadge mock={resultado.mock} /> Ahorrarías <strong>{formatSoles(resultado.ahorro_mensual_soles)}</strong> al mes
          (~{formatSoles(resultado.ahorro_anual_soles)} al año). {resultado.explicacion}
        </p>
      )}
    </div>
  );
}

export function VistaRecibo() {
  const recibos = useApi<RecibosResponse>("/recibos");
  const [mesElegido, setMesElegido] = useState<string | null>(null);
  // Mientras `recibos` no haya cargado no sabemos cual es "el ultimo mes", asi
  // que el fetch del detalle queda en null (sin pedir nada) hasta que se resuelva.
  const ultimoMes = recibos.tipo === "listo" ? recibos.datos.meses.at(-1)?.mes ?? null : null;
  const mes = mesElegido ?? ultimoMes;
  const detalle = useApi<ReciboDetalle>(mes ? `/recibos/${mes}` : null);

  if (recibos.tipo === "cargando") return <Cargando />;
  if (recibos.tipo === "error") return <ErrorVista mensaje={recibos.mensaje} />;
  if (recibos.datos.meses.length === 0) return <Vacio />;

  const meses = recibos.datos.meses;

  return (
    <section>
      <header className="recibo-header">
        <MockBadge mock={recibos.datos.mock} />
        <h2>Tu recibo explicado</h2>
        <select value={mes} onChange={(e) => setMesElegido(e.target.value)}>
          {meses.map((m) => (
            <option key={m.mes} value={m.mes}>{m.mes}</option>
          ))}
        </select>
      </header>

      <div className="recibo-charts">
        <div className="card">
          <p className="evidencia-titulo">Total mensual (S/)</p>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={meses} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke="var(--gridline)" />
              <XAxis dataKey="mes" tickFormatter={mesCorto} stroke="var(--axis)" tick={{ fill: "var(--text-muted)", fontSize: 12 }} />
              <YAxis stroke="var(--axis)" tick={{ fill: "var(--text-muted)", fontSize: 12 }} width={48} />
              <Tooltip contentStyle={{ background: "var(--surface-1)", border: "1px solid var(--border)" }} />
              <Bar dataKey="total_soles" fill="var(--series-1)" radius={[3, 3, 0, 0]} isAnimationActive={false} />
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
              <Tooltip contentStyle={{ background: "var(--surface-1)", border: "1px solid var(--border)" }} />
              <Line type="monotone" dataKey="precio_energia_usd_mwh" stroke="var(--series-2)" strokeWidth={2} dot={{ r: 3 }} isAnimationActive={false} />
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

      {detalle.tipo === "cargando" && <Cargando />}
      {detalle.tipo === "error" && <ErrorVista mensaje={detalle.mensaje} />}
      {detalle.tipo === "listo" && (
        <div className="card recibo-detalle">
          <MockBadge mock={detalle.datos.mock} />
          <p className="recibo-total">Total de {mes}: <strong>{formatSoles(detalle.datos.total_soles)}</strong></p>
          <ul className="recibo-cargos">
            {detalle.datos.cargos.map((c) => (
              <li key={c.concepto}>
                <span>{c.concepto_simple}</span>
                <strong>{formatSoles(c.monto_soles)}</strong>
                {!c.controlable && <span className="recibo-cargo-fijo">cargo fijo</span>}
              </li>
            ))}
          </ul>
        </div>
      )}

      <Simulador />
    </section>
  );
}
