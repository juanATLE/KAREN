import { useEffect, useRef, useState } from "react";
import { get, post } from "../../api";
import type { EstadoProceso } from "../../types";

export function PasoProcesar({ tiendaId, onLista }: { tiendaId: string; onLista: () => void }) {
  const [estado, setEstado] = useState<EstadoProceso | null>(null);
  const [error, setError] = useState<string | null>(null);
  const temporizador = useRef<number | null>(null);

  const detener = () => {
    if (temporizador.current) window.clearInterval(temporizador.current);
    temporizador.current = null;
  };

  const seguir = () => {
    detener();
    temporizador.current = window.setInterval(async () => {
      try {
        const e = await get<EstadoProceso>(`/tiendas/${tiendaId}/estado`);
        setEstado(e);
        if (e.estado !== "procesando") detener();
      } catch (err) {
        setError((err as Error).message);
        detener();
      }
    }, 1200);
  };

  useEffect(() => {
    get<EstadoProceso>(`/tiendas/${tiendaId}/estado`).then((e) => {
      setEstado(e);
      if (e.estado === "procesando") seguir();
    });
    return detener;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tiendaId]);

  async function lanzar() {
    setError(null);
    try {
      setEstado(await post<EstadoProceso>(`/tiendas/${tiendaId}/procesar`, {}));
      seguir();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  const procesando = estado?.estado === "procesando";

  return (
    <div className="paso">
      <h2>KAREN analiza tu tienda</h2>
      <p className="paso-ayuda">
        Cruza tus recibos con el consumo de cada medidor para encontrar dónde ahorrar: el pico de 7 pm, la energía
        reactiva, lo que queda prendido de noche, tu potencia contratada y el precio de la energía.
      </p>

      {procesando && estado && (
        <div className="progreso" role="progressbar" aria-valuenow={Math.round(estado.progreso * 100)} aria-valuemin={0} aria-valuemax={100}>
          <div className="progreso-barra" style={{ width: `${Math.max(5, estado.progreso * 100)}%` }} />
          <span>{estado.paso}…</span>
        </div>
      )}

      {estado?.estado === "lista" && (
        <div className="procesar-listo">
          <strong>¡Listo! Tu tienda ya tiene su análisis.</strong>
          {estado.avisos.length > 0 && (
            <>
              <p>Lo que no se pudo calcular por falta de datos:</p>
              <ul className="recibo-avisos">
                {estado.avisos.map((a) => (
                  <li key={a}>{a}</li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}

      {estado?.estado === "error" && <p className="paso-error">{estado.error}</p>}
      {error && <p className="paso-error">{error}</p>}

      <div className="paso-acciones">
        {estado?.estado === "lista" ? (
          <>
            <button className="button-secundario" onClick={lanzar}>
              Volver a analizar
            </button>
            <button onClick={onLista}>Ver mi tienda</button>
          </>
        ) : (
          <button onClick={lanzar} disabled={procesando}>
            {procesando ? "Analizando…" : "Analizar mi tienda"}
          </button>
        )}
      </div>
    </div>
  );
}
