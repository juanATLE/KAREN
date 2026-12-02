import type { EnlacePos } from "./layout";
import { CATEGORIA_COLORES, type Categoria } from "./paleta";

const GRIS_INFRA = "#888780";

export function Enlace({ enlace, atenuado }: { enlace: EnlacePos; atenuado: boolean }) {
  const { x1, y1, x2, y2, grosor, categoria, punteado } = enlace;
  const color = categoria ? CATEGORIA_COLORES[categoria as Categoria]?.borde ?? GRIS_INFRA : GRIS_INFRA;
  const opacidad = categoria ? 0.35 : 0.28;
  // Bezier cubica horizontal: los puntos de control salen/entran en horizontal
  // de cada forma, para una curva suave tipo Sankey.
  const cx1 = x1 + (x2 - x1) * 0.5;
  const cx2 = x1 + (x2 - x1) * 0.5;
  const d = `M ${x1} ${y1} C ${cx1} ${y1}, ${cx2} ${y2}, ${x2} ${y2}`;

  return (
    <path
      d={d}
      fill="none"
      stroke={color}
      strokeWidth={grosor}
      strokeOpacity={atenuado ? opacidad * 0.4 : opacidad}
      strokeLinecap="round"
      strokeDasharray={punteado ? `${Math.max(3, grosor)} ${Math.max(3, grosor * 0.7)}` : undefined}
      style={{ transition: "stroke-opacity 150ms ease" }}
    />
  );
}
