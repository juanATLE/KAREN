import { EstadoBadge } from "../EstadoBadge";
import { gradienteId } from "../Defs";
import { colorCategoria } from "../paleta";
import type { FormaProps } from "./tipos";
import { NodoInteractivo } from "./NodoInteractivo";

/** Nivel 2 (tablero general): cuadrado redondeado, alto ∝ √soles. */
export function CuadroTablero({ nodo, ...resto }: FormaProps) {
  const { x, y, tamano } = nodo;
  const color = colorCategoria(nodo.categoria as Parameters<typeof colorCategoria>[0]);
  return (
    <NodoInteractivo nodo={nodo} {...resto}>
      <rect
        x={x - tamano / 2}
        y={y - tamano / 2}
        width={tamano}
        height={tamano}
        rx={8}
        fill={`url(#${gradienteId(nodo.categoria as Parameters<typeof gradienteId>[0])})`}
        stroke={color.borde}
        strokeWidth={1.2}
        filter="url(#sombra-suave)"
      />
      <EstadoBadge cx={x} cy={y} radioNodo={tamano / 2} estado={nodo.estado} />
    </NodoInteractivo>
  );
}
