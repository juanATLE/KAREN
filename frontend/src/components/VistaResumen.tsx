import { useApi } from "../useApi";
import type { HallazgosResponse, Resumen } from "../types";
import { Cargando, ErrorVista, MockBadge, Vacio } from "./EstadoVista";
import { HallazgoCard } from "./HallazgoCard";

function formatSoles(n: number) {
  return `S/ ${n.toLocaleString("es-PE", { maximumFractionDigits: 0 })}`;
}

export function VistaResumen() {
  const resumen = useApi<Resumen>("/resumen");
  const hallazgos = useApi<HallazgosResponse>("/hallazgos");

  if (resumen.tipo === "cargando" || hallazgos.tipo === "cargando") return <Cargando />;
  if (resumen.tipo === "error") return <ErrorVista mensaje={resumen.mensaje} />;
  if (hallazgos.tipo === "error") return <ErrorVista mensaje={hallazgos.mensaje} />;

  const r = resumen.datos;
  const lista = [...hallazgos.datos.hallazgos].sort((a, b) => {
    const pa = a.ahorro_anual_soles?.max ?? -1;
    const pb = b.ahorro_anual_soles?.max ?? -1;
    return pb - pa;
  });

  if (lista.length === 0) return <Vacio mensaje="Todavía no hay hallazgos para esta tienda." />;

  return (
    <section>
      <header className="resumen-hero">
        <MockBadge mock={r.mock} />
        <p className="resumen-subtitulo">{r.tienda} · {r.periodo}</p>
        <h1 className="resumen-numero">
          Tu tienda puede ahorrar
          <br />
          <span className="resumen-numero-cifra">
            {formatSoles(r.ahorro_anual_soles.min)}–{formatSoles(r.ahorro_anual_soles.max)}
          </span>{" "}
          al año
        </h1>
        <p className="resumen-gasto">
          Gastas en promedio <strong>{formatSoles(r.gasto_mensual_promedio_soles)}</strong> al mes
          {r.variacion_gasto_pct != null && (
            <> · {r.variacion_gasto_pct > 0 ? "subió" : "bajó"} {Math.abs(r.variacion_gasto_pct).toFixed(0)}% desde el primer mes</>
          )}
        </p>
        {r.mensaje_principal && <p className="resumen-mensaje">{r.mensaje_principal}</p>}
      </header>

      <h2 className="resumen-seccion-titulo">Empieza por aquí</h2>
      <div className="hallazgo-lista">
        {lista.map((h, i) => (
          <HallazgoCard key={h.id} hallazgo={h} destacado={i === 0} />
        ))}
      </div>
    </section>
  );
}
