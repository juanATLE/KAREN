import { ESTADO_COLORES, type Estado } from "./paleta";

/**
 * Aura (anillo + glow) y distintivo de estado, compartidos por las 4 formas.
 * El estado NUNCA depende solo del color: siempre hay un simbolo (!/✓/?) en
 * el distintivo (specs/06-unifilar-grafo.md § Aura, § Accesibilidad).
 */
export function EstadoBadge({ cx, cy, radioNodo, estado }: { cx: number; cy: number; radioNodo: number; estado: Estado }) {
  const c = ESTADO_COLORES[estado];
  const anilloAncho = estado === "rojo" ? 2.5 : 2;
  const distintivoOffset = radioNodo * 0.78;
  const dcx = cx + distintivoOffset;
  const dcy = cy - distintivoOffset;

  return (
    <g>
      {c.anillo && (
        <circle
          cx={cx}
          cy={cy}
          r={radioNodo + 5}
          fill="none"
          stroke={c.anillo}
          strokeWidth={anilloAncho}
          filter="url(#glow-aura)"
        />
      )}
      <circle cx={dcx} cy={dcy} r={6.5} fill={c.distintivo} stroke="var(--surface-1, #fff)" strokeWidth={1.2} />
      <text x={dcx} y={dcy} textAnchor="middle" dominantBaseline="central" fontSize={8} fontWeight={700} fill={c.textoDistintivo}>
        {c.simbolo}
      </text>
    </g>
  );
}
