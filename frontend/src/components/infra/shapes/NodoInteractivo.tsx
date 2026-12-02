import type { ReactNode } from "react";
import { formatoSoles } from "../formato";
import type { NodoPos } from "../layout";
import { ESTADO_COLORES } from "../paleta";

/**
 * Envoltorio comun de interaccion para las 4 formas: foco de teclado,
 * aria-label, click/Enter, y la transicion de opacidad (<=150ms, specs/06
 * prohibe cualquier otro movimiento/animacion).
 */
export function NodoInteractivo({
  nodo,
  atenuado,
  seleccionado,
  onClick,
  onHoverEnter,
  onHoverLeave,
  children,
}: {
  nodo: NodoPos;
  atenuado: boolean;
  seleccionado: boolean;
  onClick: () => void;
  onHoverEnter: () => void;
  onHoverLeave: () => void;
  children: ReactNode;
}) {
  const label = `${nodo.nombreSimple}, ${formatoSoles(nodo.soles)} al mes, estado: ${ESTADO_COLORES[nodo.estado].nombre}`;
  return (
    <g
      role="button"
      tabIndex={0}
      aria-label={label}
      onClick={onClick}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onClick();
        }
      }}
      onMouseEnter={onHoverEnter}
      onMouseLeave={onHoverLeave}
      onFocus={onHoverEnter}
      onBlur={onHoverLeave}
      style={{
        cursor: "pointer",
        opacity: atenuado ? 0.3 : 1,
        transition: "opacity 150ms ease",
        outline: seleccionado ? "none" : undefined,
      }}
    >
      <title>
        {nodo.nombre} — {formatoSoles(nodo.soles)}/mes ({nodo.pctTotal.toFixed(1)}% del total)
      </title>
      {children}
    </g>
  );
}
