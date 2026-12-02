import { EstadoBadge } from "../EstadoBadge";
import { gradienteId } from "../Defs";
import { COLOR_INFRAESTRUCTURA } from "../paleta";
import type { FormaProps } from "./tipos";
import { NodoInteractivo } from "./NodoInteractivo";

/** Nivel 0 (acometida): rombo, tamano fijo. Infraestructura, no consumo. */
export function Rombo({ nodo, ...resto }: FormaProps) {
  const { x, y, tamano } = nodo;
  const r = tamano / 2;
  const puntos = [`${x},${y - r}`, `${x + r},${y}`, `${x},${y + r}`, `${x - r},${y}`].join(" ");
  return (
    <NodoInteractivo nodo={nodo} {...resto}>
      <polygon
        points={puntos}
        fill={`url(#${gradienteId(null)})`}
        stroke={COLOR_INFRAESTRUCTURA.relleno}
        strokeWidth={1}
        filter="url(#sombra-suave)"
      />
      <EstadoBadge cx={x} cy={y} radioNodo={r} estado={nodo.estado} />
    </NodoInteractivo>
  );
}
