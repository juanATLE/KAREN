import { useEffect, useState } from "react";
import { ApiError, get, subir } from "../../api";
import type { ConsumoPreview } from "../../types";

const ROL: Record<string, string> = {
  fecha: "Fecha", hora: "Hora", fecha_hora: "Fecha y hora", tablero: "Tablero", punto: "Medidor",
  potencia: "Potencia activa", energia: "Energía activa (contador)", energia_reactiva: "Energía reactiva (contador)",
};

const UNIDAD: Record<string, string> = {
  kW: "kW",
  MW: "MW → se convierte a kW",
  desconocida: "No se pudo saber (¿apagado?)",
};

export function PasoConsumo({ tiendaId, onSiguiente }: { tiendaId: string; onSiguiente: () => void }) {
  const [prev, setPrev] = useState<ConsumoPreview | null>(null);
  const [ocupado, setOcupado] = useState<string | null>("Cargando…");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    get<ConsumoPreview>(`/tiendas/${tiendaId}/consumo`)
      .then(setPrev)
      .catch((e) => {
        if (!(e instanceof ApiError && e.status === 404)) setError(e.message);
      })
      .finally(() => setOcupado(null));
  }, [tiendaId]);

  async function cargar(archivos: FileList | null) {
    const a = archivos?.[0];
    if (!a) return;
    setOcupado(`Subiendo y analizando ${a.name} (${(a.size / 1e6).toFixed(0)} MB). Puede tardar un par de minutos…`);
    setError(null);
    try {
      setPrev(await subir<ConsumoPreview>(`/tiendas/${tiendaId}/consumo`, "archivo", [a]));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setOcupado(null);
    }
  }

  return (
    <div className="paso">
      <h2>Sube el consumo de tus medidores</h2>
      <p className="paso-ayuda">
        Un CSV con una fila por lectura: fecha y hora, tablero, medidor, potencia activa y el contador de energía. KAREN
        reconoce los nombres de columna más comunes y detecta si la potencia viene en kW o MW.
      </p>

      <label className={`zona-carga${ocupado ? " ocupada" : ""}`}>
        <input type="file" accept=".csv,text/csv" disabled={!!ocupado} onChange={(e) => cargar(e.target.files)} />
        <strong>{ocupado ?? (prev ? "Reemplazar el CSV" : "Elige el CSV de medidores")}</strong>
        {prev && !ocupado && <small>Si lo reemplazas, el mapa se vuelve a proponer.</small>}
      </label>

      {error && <p className="paso-error">{error}</p>}

      {prev && !ocupado && (
        <>
          <div className="consumo-resumen">
            <div>
              <span>Lecturas</span>
              <strong>{prev.filas.toLocaleString("es-PE")}</strong>
            </div>
            <div>
              <span>Desde</span>
              <strong>{prev.desde.slice(0, 10)}</strong>
            </div>
            <div>
              <span>Hasta</span>
              <strong>{prev.hasta.slice(0, 10)}</strong>
            </div>
            <div>
              <span>Medidores</span>
              <strong>{prev.medidores.length}</strong>
            </div>
          </div>

          <details className="consumo-columnas">
            <summary>Columnas que reconocimos</summary>
            <ul>
              {Object.entries(prev.columnas).map(([rol, col]) => (
                <li key={rol}>
                  <strong>{ROL[rol] ?? rol}:</strong> {col}
                </li>
              ))}
            </ul>
          </details>

          <table className="tabla-simple">
            <thead>
              <tr>
                <th>Tablero</th>
                <th>Medidor</th>
                <th>Lecturas</th>
                <th>Unidad detectada</th>
              </tr>
            </thead>
            <tbody>
              {prev.medidores.map((m) => (
                <tr key={`${m.tablero}|${m.punto}`}>
                  <td>{m.tablero}</td>
                  <td>{m.punto}</td>
                  <td>{m.filas.toLocaleString("es-PE")}</td>
                  <td className={m.unidad_detectada === "desconocida" ? "texto-aviso" : undefined}>{UNIDAD[m.unidad_detectada]}</td>
                </tr>
              ))}
            </tbody>
          </table>

          {prev.avisos.length > 0 && (
            <ul className="recibo-avisos">
              {prev.avisos.map((a) => (
                <li key={a}>{a}</li>
              ))}
            </ul>
          )}
        </>
      )}

      <div className="paso-acciones">
        <button onClick={onSiguiente} disabled={!prev || !!ocupado}>
          Seguir al mapa
        </button>
      </div>
    </div>
  );
}
