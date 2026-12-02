import { useApi } from "../useApi";
import type { HallazgosResponse, Resumen } from "../types";
import { Cargando, ErrorVista, MockBadge, Vacio } from "./EstadoVista";
import { HallazgoCard } from "./HallazgoCard";

const mil = (n: number) => Math.round(n / 1000).toLocaleString("es-PE");
const soles = (n: number) => `S/ ${n.toLocaleString("es-PE", { maximumFractionDigits: 0 })}`;

/** Onda de corriente alterna decorativa del encabezado. */
function Onda() {
  const puntos = Array.from({ length: 121 }, (_, i) => {
    const x = i * 5;
    const y = 60 + Math.sin(i / 6.5) * 26 * (0.45 + 0.55 * Math.sin(i / 38));
    return `${x},${y.toFixed(1)}`;
  }).join(" ");
  return (
    <svg className="hero-onda" viewBox="0 0 600 120" preserveAspectRatio="none" aria-hidden>
      <polyline points={puntos} />
      <polyline points={puntos} transform="translate(0 14)" />
    </svg>
  );
}

export function VistaResumen() {
  const resumen = useApi<Resumen>("/resumen");
  const hallazgos = useApi<HallazgosResponse>("/hallazgos");

  if (resumen.tipo === "cargando" || hallazgos.tipo === "cargando") return <Cargando />;
  if (resumen.tipo === "error") return <ErrorVista mensaje={resumen.mensaje} />;
  if (hallazgos.tipo === "error") return <ErrorVista mensaje={hallazgos.mensaje} />;

  const r = resumen.datos;
  const lista = [...hallazgos.datos.hallazgos].sort(
    (a, b) => (b.ahorro_anual_soles?.max ?? -1) - (a.ahorro_anual_soles?.max ?? -1),
  );
  if (lista.length === 0) return <Vacio mensaje="Todavía no hay hallazgos para esta tienda." />;

  const urgentes = lista.filter((h) => h.severidad === "alta").length;
  const escala = Math.max(1, ...lista.map((h) => h.ahorro_anual_soles?.max ?? 0));
  const variacion = r.variacion_gasto_pct;

  return (
    <section className="resumen">
      <header className="hero">
        <Onda />
        <div className="hero-principal">
          <p className="hero-contexto">
            {r.tienda} · {r.periodo} <MockBadge mock={r.mock} />
          </p>
          <h1 title={`${soles(r.ahorro_anual_soles.min)} – ${soles(r.ahorro_anual_soles.max)} al año`}>
            <span className="hero-etiqueta">Puedes ahorrar</span>
            <span className="hero-monto">
              S/ {mil(r.ahorro_anual_soles.min)}–{mil(r.ahorro_anual_soles.max)} mil
            </span>
            <span className="hero-etiqueta">al año</span>
          </h1>
          {r.mensaje_principal && <p className="hero-mensaje">{r.mensaje_principal}</p>}
        </div>

        <dl className="hero-datos">
          <div>
            <dt>Gasto al mes</dt>
            <dd>S/ {mil(r.gasto_mensual_promedio_soles)} mil</dd>
          </div>
          {variacion != null && (
            <div className={variacion > 0 ? "malo" : "bueno"}>
              <dt>Recibo vs. 1.er mes</dt>
              <dd>
                {variacion > 0 ? "▲ +" : "▼ −"}
                {Math.abs(variacion).toFixed(0)}%
              </dd>
            </div>
          )}
          <div className={urgentes > 0 ? "malo" : undefined}>
            <dt>Urgentes</dt>
            <dd>
              {urgentes}
              <small> de {lista.length}</small>
            </dd>
          </div>
        </dl>
      </header>

      <div className="prioridades-cabecera">
        <h2>Tus prioridades</h2>
        <span>Toca una para ver el porqué y el gráfico</span>
      </div>
      <ol className="prioridades">
        {lista.map((h, i) => (
          <HallazgoCard key={h.id} hallazgo={h} rank={i + 1} escala={escala} />
        ))}
      </ol>
    </section>
  );
}
