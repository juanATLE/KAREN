import { useApi } from "../useApi";
import type { HallazgosResponse, Resumen } from "../types";
import { IconFlecha, IconKaren, IconRecibo, IconTienda } from "../icons";
import { Cargando, ErrorVista, MockBadge, Vacio } from "./EstadoVista";
import { HallazgoCard } from "./HallazgoCard";

function formatSoles(n: number) {
  return `S/ ${n.toLocaleString("es-PE", { maximumFractionDigits: 0 })}`;
}

function formatMiles(n: number) {
  return `S/ ${(n / 1000).toLocaleString("es-PE", { maximumFractionDigits: 1 })} mil`;
}

export function VistaResumen({ onNavegar }: { onNavegar: (pestana: "unifilar" | "recibo") => void }) {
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

  const urgentes = lista.filter((h) => h.severidad === "alta").length;
  const ahorroMesMin = r.ahorro_anual_soles.min / 12;
  const ahorroMesMax = r.ahorro_anual_soles.max / 12;

  return (
    <section>
      <header className="resumen-hero">
        <div className="karen-saludo">
          <span className="karen-avatar">
            <IconKaren width={26} height={26} />
          </span>
          <div>
            <p className="karen-hola">
              Hola, soy <strong>KAREN</strong>
              <MockBadge mock={r.mock} />
            </p>
            <p className="karen-sigla">Kernel de Análisis de Redes Eléctricas y Negocio</p>
          </div>
        </div>

        <p className="resumen-subtitulo">
          Revisé los recibos y el consumo de {r.tienda} · {r.periodo}
        </p>
        <h1 className="resumen-numero">
          Tu tienda puede ahorrar
          <br />
          <span className="resumen-numero-cifra">
            {formatSoles(r.ahorro_anual_soles.min)}–{formatSoles(r.ahorro_anual_soles.max)}
          </span>{" "}
          al año
        </h1>
        {r.mensaje_principal && <p className="resumen-mensaje">{r.mensaje_principal}</p>}
      </header>

      <div className="kpi-fila">
        <div className="kpi">
          <span className="kpi-etiqueta">Gastas al mes</span>
          <span className="kpi-valor">{formatSoles(r.gasto_mensual_promedio_soles)}</span>
          <span className="kpi-nota">promedio del periodo</span>
        </div>
        {r.variacion_gasto_pct != null && (
          <div className={`kpi${r.variacion_gasto_pct > 0 ? " kpi-alerta" : ""}`}>
            <span className="kpi-etiqueta">Tu recibo</span>
            <span className="kpi-valor">
              {r.variacion_gasto_pct > 0 ? "+" : "−"}
              {Math.abs(r.variacion_gasto_pct).toFixed(0)}%
            </span>
            <span className="kpi-nota">{r.variacion_gasto_pct > 0 ? "subió" : "bajó"} desde el primer mes</span>
          </div>
        )}
        <div className={`kpi${urgentes > 0 ? " kpi-alerta" : ""}`}>
          <span className="kpi-etiqueta">Urgentes</span>
          <span className="kpi-valor">{urgentes}</span>
          <span className="kpi-nota">de {lista.length} puntos detectados</span>
        </div>
        <div className="kpi kpi-bueno">
          <span className="kpi-etiqueta">Podrías ahorrar al mes</span>
          <span className="kpi-valor">
            {formatMiles(ahorroMesMin)}–{formatMiles(ahorroMesMax).replace("S/ ", "")}
          </span>
          <span className="kpi-nota">si aplicas todo</span>
        </div>
      </div>

      <div className="ruta">
        <p className="ruta-titulo">Cómo usar KAREN</p>
        <ol className="ruta-pasos">
          <li>
            <a href="#prioridades" className="ruta-paso">
              <span className="ruta-num">1</span>
              <span>
                <strong>Revisa tus prioridades</strong>
                <small>Lo que más ahorra, primero</small>
              </span>
            </a>
          </li>
          <li>
            <button className="ruta-paso" onClick={() => onNavegar("unifilar")}>
              <span className="ruta-num">2</span>
              <IconTienda />
              <span>
                <strong>Mira dónde se gasta</strong>
                <small>El mapa eléctrico de tu tienda</small>
              </span>
              <IconFlecha className="ruta-flecha" />
            </button>
          </li>
          <li>
            <button className="ruta-paso" onClick={() => onNavegar("recibo")}>
              <span className="ruta-num">3</span>
              <IconRecibo />
              <span>
                <strong>Entiende tu recibo</strong>
                <small>Por qué subió y qué controlas</small>
              </span>
              <IconFlecha className="ruta-flecha" />
            </button>
          </li>
        </ol>
        <p className="ruta-chat">¿Dudas con algún término? Pregúntame en el chat de la derecha.</p>
      </div>

      <h2 className="resumen-seccion-titulo" id="prioridades">
        Tus prioridades · empieza por la primera
      </h2>
      <div className="hallazgo-lista">
        {lista.map((h, i) => (
          <HallazgoCard key={h.id} hallazgo={h} destacado={i === 0} />
        ))}
      </div>
    </section>
  );
}
