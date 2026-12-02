import { EstadoBadge } from "../EstadoBadge";
import { gradienteId } from "../Defs";
import { COLOR_INFRAESTRUCTURA } from "../paleta";
import type { FormaProps } from "./tipos";
import { NodoInteractivo } from "./NodoInteractivo";

function puntosHexagono(cx: number, cy: number, r: number): string {
  const pts: string[] = [];
  for (let i = 0; i < 6; i++) {
    const ang = (Math.PI / 3) * i - Math.PI / 2;
    pts.push(`${cx + r * Math.cos(ang)},${cy + r * Math.sin(ang)}`);
  }
  return pts.join(" ");
}

/** Nivel 1 (transformador): hexagono con texto corto dentro (ej. "TR-1"). */
export function Hexagono({ nodo, ...resto }: FormaProps) {
  const { x, y, tamano, id } = nodo;
  const r = tamano / 2;
  return (
    <NodoInteractivo nodo={nodo} {...resto}>
      <polygon
        points={puntosHexagono(x, y, r)}
        fill={`url(#${gradienteId(null)})`}
        stroke={COLOR_INFRAESTRUCTURA.relleno}
        strokeWidth={1}
        filter="url(#sombra-suave)"
      />
      <text x={x} y={y} textAnchor="middle" dominantBaseline="central" fontSize={9} fontWeight={600} fill={COLOR_INFRAESTRUCTURA.texto}>
        {id}
      </text>
      <EstadoBadge cx={x} cy={y} radioNodo={r} estado={nodo.estado} />
    </NodoInteractivo>
  );
}
