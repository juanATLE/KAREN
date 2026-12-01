export function Cargando() {
  return <p className="estado-vista">Cargando…</p>;
}

export function ErrorVista({ mensaje }: { mensaje: string }) {
  return <p className="estado-vista estado-error">{mensaje}</p>;
}

export function Vacio({ mensaje = "No hay datos todavía." }: { mensaje?: string }) {
  return <p className="estado-vista">{mensaje}</p>;
}

export function MockBadge({ mock }: { mock: boolean }) {
  if (!mock || !import.meta.env.DEV) return null;
  return <span className="mock-badge">demo</span>;
}
