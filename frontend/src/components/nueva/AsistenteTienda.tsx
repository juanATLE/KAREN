import { useEffect, useState } from "react";
import { get } from "../../api";
import type { Tienda } from "../../types";
import { PasoConsumo } from "./PasoConsumo";
import { PasoDatos } from "./PasoDatos";
import { PasoMapa } from "./PasoMapa";
import { PasoProcesar } from "./PasoProcesar";
import { PasoRecibos } from "./PasoRecibos";

const PASOS = [
  { clave: "datos", titulo: "Tu tienda", ayuda: "Nombre y horario" },
  { clave: "recibos", titulo: "Recibos", ayuda: "PDFs de luz" },
  { clave: "consumo", titulo: "Medidores", ayuda: "CSV de consumo" },
  { clave: "mapa", titulo: "Mapa", ayuda: "Qué alimenta a qué" },
  { clave: "procesada", titulo: "Análisis", ayuda: "KAREN revisa todo" },
] as const;

type Clave = (typeof PASOS)[number]["clave"];

function primerPendiente(t: Tienda | null): number {
  if (!t) return 0;
  const i = PASOS.findIndex((p) => !t.pasos[p.clave as Clave]);
  return i === -1 ? PASOS.length - 1 : i;
}

/** Asistente "Nueva tienda" (specs/07-multitienda.md). Retoma donde quedó. */
export function AsistenteTienda({
  tiendaId,
  onCancelar,
  onLista,
}: {
  tiendaId: string | null;
  onCancelar: () => void;
  onLista: (id: string) => void;
}) {
  const [tienda, setTienda] = useState<Tienda | null>(null);
  const [paso, setPaso] = useState(0);
  const [cargando, setCargando] = useState(!!tiendaId);

  async function refrescar(id: string, avanzar = false) {
    const t = await get<Tienda>(`/tiendas/${id}`);
    setTienda(t);
    if (avanzar) setPaso(primerPendiente(t));
    return t;
  }

  useEffect(() => {
    if (!tiendaId) return;
    refrescar(tiendaId, true).finally(() => setCargando(false));
  }, [tiendaId]);

  if (cargando) return <p className="estado-vista">Cargando…</p>;

  const id = tienda?.id ?? null;
  const siguiente = async () => {
    if (id) await refrescar(id);
    setPaso((p) => Math.min(p + 1, PASOS.length - 1));
  };

  return (
    <section className="asistente">
      <header className="asistente-cabecera">
        <div>
          <h1>{tienda ? tienda.config.nombre : "Nueva tienda"}</h1>
          <p>KAREN te guía en 5 pasos. Puedes salir y volver: todo queda guardado.</p>
        </div>
        <button className="button-secundario" onClick={onCancelar}>
          Salir
        </button>
      </header>

      <ol className="asistente-pasos">
        {PASOS.map((p, i) => {
          const hecho = tienda ? tienda.pasos[p.clave as Clave] : false;
          const alcanzable = i === 0 || (!!tienda && PASOS.slice(0, i).every((q) => tienda.pasos[q.clave as Clave] || q.clave === "procesada"));
          return (
            <li key={p.clave}>
              <button
                className={`asistente-paso${i === paso ? " activo" : ""}${hecho ? " hecho" : ""}`}
                disabled={!alcanzable}
                onClick={() => setPaso(i)}
                aria-current={i === paso ? "step" : undefined}
              >
                <span className="asistente-paso-num">{hecho ? "✓" : i + 1}</span>
                <span>
                  <strong>{p.titulo}</strong>
                  <small>{p.ayuda}</small>
                </span>
              </button>
            </li>
          );
        })}
      </ol>

      <div className="asistente-cuerpo card">
        {paso === 0 && (
          <PasoDatos
            tienda={tienda}
            onCreada={async (nuevoId) => {
              await refrescar(nuevoId);
              setPaso(1);
            }}
            onSiguiente={siguiente}
          />
        )}
        {paso === 1 && id && <PasoRecibos tiendaId={id} onSiguiente={siguiente} />}
        {paso === 2 && id && <PasoConsumo tiendaId={id} onSiguiente={siguiente} />}
        {paso === 3 && id && <PasoMapa tiendaId={id} onSiguiente={siguiente} />}
        {paso === 4 && id && <PasoProcesar tiendaId={id} onLista={() => onLista(id)} />}
      </div>
    </section>
  );
}
