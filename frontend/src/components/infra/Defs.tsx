import { CATEGORIA_COLORES, COLOR_INFRAESTRUCTURA, type Categoria } from "./paleta";

function mezclarConBlanco(hex: string, pct: number): string {
  const n = parseInt(hex.slice(1), 16);
  const r = (n >> 16) & 255;
  const g = (n >> 8) & 255;
  const b = n & 255;
  const mezcla = (c: number) => Math.round(c + (255 - c) * pct);
  return `rgb(${mezcla(r)}, ${mezcla(g)}, ${mezcla(b)})`;
}

export const gradienteId = (categoria: Categoria | null) => `grad-${categoria ?? "infra"}`;

/**
 * Degradados radiales + filtros de glow/sombra, renderizados UNA sola vez
 * dentro del <defs> del SVG. Tratamiento "estilo Spore" (orbe glossy): el
 * centro se aclara ~25% hacia blanco, el borde usa el hex exacto de la
 * categoria -- el significado del color no cambia, solo su superficie.
 */
export function InfraDefs() {
  const categorias = Object.entries(CATEGORIA_COLORES) as [Categoria, (typeof CATEGORIA_COLORES)[Categoria]][];
  return (
    <defs>
      {categorias.map(([cat, c]) =>
        cat === "no_medido" ? null : (
          <radialGradient key={cat} id={gradienteId(cat)} cx="35%" cy="30%" r="75%">
            <stop offset="0%" stopColor={mezclarConBlanco(c.relleno, 0.25)} />
            <stop offset="100%" stopColor={c.relleno} />
          </radialGradient>
        ),
      )}
      <radialGradient id={gradienteId(null)} cx="35%" cy="30%" r="75%">
        <stop offset="0%" stopColor={mezclarConBlanco(COLOR_INFRAESTRUCTURA.relleno, 0.25)} />
        <stop offset="100%" stopColor={COLOR_INFRAESTRUCTURA.relleno} />
      </radialGradient>

      {/* Aura "membrana" detras del anillo rojo/amarillo (glow estatico, sin animar) */}
      <filter id="glow-aura" x="-80%" y="-80%" width="260%" height="260%">
        <feGaussianBlur stdDeviation="2.4" result="blur" />
        <feMerge>
          <feMergeNode in="blur" />
          <feMergeNode in="SourceGraphic" />
        </feMerge>
      </filter>

      {/* Sombra suave bajo cada forma, para dar volumen ("celulas" del organismo) */}
      <filter id="sombra-suave" x="-50%" y="-50%" width="200%" height="200%">
        <feDropShadow dx="0" dy="1.5" stdDeviation="1.6" floodColor="#000000" floodOpacity="0.22" />
      </filter>
    </defs>
  );
}
