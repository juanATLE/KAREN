import { useEffect, useMemo, useState } from "react";
import type { Unifilar } from "../../types";
import { Enlace } from "./Enlace";
import { InfraDefs } from "./Defs";
import { formatoSoles } from "./formato";
import { Leyenda } from "./Leyenda";
import { calcularLayout, type NodoPos } from "./layout";
import { PanelDetalle } from "./PanelDetalle";
import { CirculoArea } from "./shapes/CirculoArea";
import { CuadroTablero } from "./shapes/CuadroTablero";
import { Hexagono } from "./shapes/Hexagono";
import { Rombo } from "./shapes/Rombo";

function Forma(props: { nodo: NodoPos; atenuado: boolean; seleccionado: boolean; onClick: () => void; onHoverEnter: () => void; onHoverLeave: () => void }) {
  switch (props.nodo.nivel) {
    case 0:
      return <Rombo {...props} />;
    case 1:
      return <Hexagono {...props} />;
    case 2:
      return <CuadroTablero {...props} />;
    default:
      return <CirculoArea {...props} />;
  }
}

export function InfraGraph({ unifilar }: { unifilar: Unifilar }) {
  const { nodos, enlaces, ancho, alto } = useMemo(() => calcularLayout(unifilar.nodos), [unifilar.nodos]);
  const porId = useMemo(() => new Map(nodos.map((n) => [n.id, n])), [nodos]);
  const [hoverId, setHoverId] = useState<string | null>(null);
  const [seleccionadoId, setSeleccionadoId] = useState<string | null>(null);

  const caminoResaltado = useMemo(() => {
    if (!hoverId) return null;
    const camino = new Set<string>();
    let actual: string | null = hoverId;
    while (actual) {
      camino.add(actual);
      actual = porId.get(actual)?.padre ?? null;
    }
    return camino;
  }, [hoverId, porId]);

  useEffect(() => {
    if (!seleccionadoId) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") setSeleccionadoId(null);
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [seleccionadoId]);

  const seleccionado = seleccionadoId ? porId.get(seleccionadoId) ?? null : null;

  if (nodos.length === 0) {
    return <p className="estado-vista">No hay datos del unifilar todavía.</p>;
  }

  return (
    <div className="infra-graph">
      <header className="infra-header">
        <p>
          Tu tienda gasta <strong>{formatoSoles(unifilar.total_mes_soles)} al mes</strong>.{" "}
          <strong>
            {unifilar.n_alertas} {unifilar.n_alertas === 1 ? "punto necesita" : "puntos necesitan"} atención
          </strong>
          .
        </p>
      </header>

      <div className="infra-layout">
        <svg
          className="infra-svg"
          viewBox={`0 0 ${ancho} ${alto}`}
          role="img"
          aria-label="Diagrama de la infraestructura eléctrica de la tienda, con el gasto en soles de cada punto"
          onClick={() => setSeleccionadoId(null)}
        >
          <title>Infraestructura eléctrica de la tienda</title>
          <desc>
            Árbol de 4 niveles (red, transformadores, tableros principales, áreas) donde el grosor de cada conexión y
            el tamaño de cada forma representan el gasto en soles; un anillo rojo o ámbar marca los puntos con
            hallazgos de ahorro.
          </desc>
          <InfraDefs />
          {enlaces.map((e) => (
            <Enlace
              key={e.id}
              enlace={e}
              atenuado={!!caminoResaltado && !(caminoResaltado.has(e.padreId) && caminoResaltado.has(e.hijoId))}
            />
          ))}
          {nodos.map((n) => (
            <g key={n.id} onClick={(ev) => ev.stopPropagation()}>
              <Forma
                nodo={n}
                atenuado={!!caminoResaltado && !caminoResaltado.has(n.id)}
                seleccionado={seleccionadoId === n.id}
                onClick={() => setSeleccionadoId(n.id)}
                onHoverEnter={() => setHoverId(n.id)}
                onHoverLeave={() => setHoverId(null)}
              />
              <Etiqueta nodo={n} />
            </g>
          ))}
        </svg>

        {seleccionado ? (
          <PanelDetalle nodo={seleccionado} onCerrar={() => setSeleccionadoId(null)} />
        ) : (
          <aside className="infra-panel infra-panel-vacio">Haz click en un punto del diagrama para ver su detalle.</aside>
        )}
      </div>

      <Leyenda nodos={nodos} />
    </div>
  );
}

function Etiqueta({ nodo }: { nodo: NodoPos }) {
  const derecha = nodo.nivel === 3;
  const x = derecha ? nodo.x + nodo.tamano + 8 : nodo.x;
  const y = derecha ? nodo.y : nodo.y + nodo.tamano / 2 + 14;
  const anchor = derecha ? "start" : "middle";
  return (
    <g>
      <text x={x} y={y} textAnchor={anchor} fontSize={12} fontWeight={500} fill="var(--text-primary)">
        {nodo.nombreSimple}
        {nodo.enRevision && (
          <tspan dx={4} fill="var(--status-warning)" fontSize={11} aria-label="dato en revisión">
            ⚠
          </tspan>
        )}
      </text>
      <text x={x} y={y + 13} textAnchor={anchor} fontSize={11} fill="var(--text-muted)">
        {formatoSoles(nodo.soles)}/mes
      </text>
    </g>
  );
}
