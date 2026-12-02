import { useState } from "react";
import { post } from "../../api";
import type { Tienda, TiendaConfig } from "../../types";

export function PasoDatos({
  tienda,
  onCreada,
  onSiguiente,
}: {
  tienda: Tienda | null;
  onCreada: (id: string) => void;
  onSiguiente: () => void;
}) {
  const [cfg, setCfg] = useState<TiendaConfig>(
    tienda?.config ?? { nombre: "", horario_apertura: "10:00", horario_cierre: "22:00", proveedor: "", tipo_cliente: "libre", tc: 3.7 },
  );
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);
  const soloLectura = !!tienda;

  async function crear(e: React.FormEvent) {
    e.preventDefault();
    setEnviando(true);
    setError(null);
    try {
      const t = await post<Tienda>("/tiendas", { ...cfg, proveedor: cfg.proveedor || null });
      onCreada(t.id);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setEnviando(false);
    }
  }

  const campo = <K extends keyof TiendaConfig>(k: K, v: TiendaConfig[K]) => setCfg((c) => ({ ...c, [k]: v }));

  return (
    <form className="paso" onSubmit={soloLectura ? (e) => (e.preventDefault(), onSiguiente()) : crear}>
      <h2>Cuéntame de tu tienda</h2>
      <p className="paso-ayuda">
        El horario sirve para saber cuándo la tienda está cerrada (y detectar equipos que se quedan prendidos).
      </p>
      <div className="form-grid">
        <label className="form-ancho">
          Nombre de la tienda
          <input required minLength={2} value={cfg.nombre} disabled={soloLectura} onChange={(e) => campo("nombre", e.target.value)} placeholder="Ej. Tiendas Peruanas – Arequipa" />
        </label>
        <label>
          Abre a las
          <input type="time" required value={cfg.horario_apertura} disabled={soloLectura} onChange={(e) => campo("horario_apertura", e.target.value)} />
        </label>
        <label>
          Cierra a las
          <input type="time" required value={cfg.horario_cierre} disabled={soloLectura} onChange={(e) => campo("horario_cierre", e.target.value)} />
        </label>
        <label>
          Proveedor de energía <small>(opcional)</small>
          <input value={cfg.proveedor ?? ""} disabled={soloLectura} onChange={(e) => campo("proveedor", e.target.value)} placeholder="Ej. Kallpa, Engie, Luz del Sur" />
        </label>
        <label>
          Tipo de cliente
          <select value={cfg.tipo_cliente} disabled={soloLectura} onChange={(e) => campo("tipo_cliente", e.target.value as TiendaConfig["tipo_cliente"])}>
            <option value="libre">Cliente libre (contrato con generador)</option>
            <option value="regulado">Cliente regulado (tarifa de distribuidora)</option>
          </select>
        </label>
        <label>
          Tipo de cambio (S/ por US$)
          <input type="number" step="0.01" min="1" required value={cfg.tc} disabled={soloLectura} onChange={(e) => campo("tc", Number(e.target.value))} />
        </label>
      </div>
      {cfg.tipo_cliente === "regulado" && (
        <p className="paso-aviso">
          Para clientes regulados KAREN todavía no desglosa los cargos tarifarios: el análisis de consumo funciona igual.
        </p>
      )}
      {error && <p className="paso-error">{error}</p>}
      <div className="paso-acciones">
        <button type="submit" disabled={enviando}>
          {soloLectura ? "Siguiente" : enviando ? "Creando…" : "Crear tienda y seguir"}
        </button>
      </div>
    </form>
  );
}
