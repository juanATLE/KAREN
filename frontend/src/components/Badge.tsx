type Severidad = "alta" | "media" | "baja";
type EstadoNodo = "rojo" | "amarillo" | "verde" | "gris";

const SEVERIDAD: Record<Severidad, { color: string; icono: string; texto: string }> = {
  alta: { color: "var(--status-critical)", icono: "●", texto: "Urgente" },
  media: { color: "var(--status-warning)", icono: "●", texto: "Atención" },
  baja: { color: "var(--status-good)", icono: "●", texto: "Menor" },
};

const ESTADO: Record<EstadoNodo, { color: string; icono: string; texto: string }> = {
  rojo: { color: "var(--status-critical)", icono: "●", texto: "Con hallazgos" },
  amarillo: { color: "var(--status-warning)", icono: "●", texto: "Revisar" },
  verde: { color: "var(--status-good)", icono: "●", texto: "Sin problemas" },
  gris: { color: "var(--status-gray)", icono: "○", texto: "Sin medidor" },
};

export function SeveridadBadge({ severidad }: { severidad: Severidad }) {
  const s = SEVERIDAD[severidad];
  return (
    <span className="badge" style={{ color: s.color }} title={s.texto}>
      <span aria-hidden>{s.icono}</span> {s.texto}
    </span>
  );
}

export function EstadoDot({ estado }: { estado: EstadoNodo }) {
  const s = ESTADO[estado];
  return <span style={{ color: s.color }} title={s.texto} aria-label={s.texto}>{s.icono}</span>;
}
