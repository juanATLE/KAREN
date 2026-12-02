import { EstadoBadge } from "../EstadoBadge";
import { gradienteId } from "../Defs";
import { colorCategoria } from "../paleta";
import type { FormaProps } from "./tipos";
import { NodoInteractivo } from "./NodoInteractivo";

/** Nivel 3 (tablero/carga): circulo, radio = 6 + 2.2·√(soles/1000).
 * `no_medido` es un circulo punteado con relleno al 60%: no es un area real
 * con medidor, es la diferencia contra el recibo. */
export function CirculoArea({ nodo, ...resto }: FormaProps) {
  const { x, y, tamano } = nodo;
  const color = colorCategoria(nodo.categoria as Parameters<typeof colorCategoria>[0]);
  const esNoMedido = nodo.categoria === "no_medido";
  return (
    <NodoInteractivo nodo={nodo} {...resto}>
      <circle
        cx={x}
        cy={y}
        r={tamano}
        fill={esNoMedido ? color.relleno : `url(#${gradienteId(nodo.categoria as Parameters<typeof gradienteId>[0])})`}
        fillOpacity={esNoMedido ? 0.6 : 1}
        stroke={color.borde}
        strokeWidth={1.2}
        strokeDasharray={esNoMedido ? "3 2" : undefined}
        filter={esNoMedido ? undefined : "url(#sombra-suave)"}
      />
      <EstadoBadge cx={x} cy={y} radioNodo={tamano} estado={nodo.estado} />
    </NodoInteractivo>
  );
}
