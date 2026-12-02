import type { NodoPos } from "../layout";

export interface FormaProps {
  nodo: NodoPos;
  atenuado: boolean;
  seleccionado: boolean;
  onClick: () => void;
  onHoverEnter: () => void;
  onHoverLeave: () => void;
}
