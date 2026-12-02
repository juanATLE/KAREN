import { useEffect, useMemo, useState } from "react";
import { get, put } from "../../api";
import type { Mapa, MapaNodo } from "../../types";

const CATEGORIAS: { valor: MapaNodo["categoria"]; nombre: string }[] = [
  { valor: null, nombre: "Mixto / otros" },
  { valor: "climatizacion", nombre: "Aire acondicionado" },
  { valor: "iluminacion", nombre: "Iluminación" },
  { valor: "agua", nombre: "Bombas de agua" },
  { valor: "ventilacion", nombre: "Ventilación" },
  { valor: "emergencia", nombre: "Emergencia" },
  { valor: "tomacorrientes", nombre: "Tomacorrientes" },
];

const TIPOS: { valor: MapaNodo["tipo"]; nombre: string }[] = [
  { valor: "transformador", nombre: "Transformador" },
  { valor: "tablero_general", nombre: "Tablero principal" },
  { valor: "tablero", nombre: "Tablero" },
  { valor: "carga", nombre: "Equipo" },
];

/** Orden en profundidad (padres antes que hijos) con la profundidad de cada nodo. */
function enOrden(nodos: MapaNodo[]): { nodo: MapaNodo; nivel: number }[] {
  const hijos = new Map<string | null, MapaNodo[]>();
  for (const n of nodos) hijos.set(n.padre, [...(hijos.get(n.padre) ?? []), n]);
  const out: { nodo: MapaNodo; nivel: number }[] = [];
  const visitar = (n: MapaNodo, nivel: number) => {
    out.push({ nodo: n, nivel });
    for (const h of hijos.get(n.id) ?? []) visitar(h, nivel + 1);
  };
  for (const r of hijos.get(null) ?? []) visitar(r, 0);
  return out;
}

function descendientes(nodos: MapaNodo[], id: string): Set<string> {
  const out = new Set<string>([id]);
  let crecio = true;
  while (crecio) {
    crecio = false;
    for (const n of nodos) if (n.padre && out.has(n.padre) && !out.has(n.id)) (out.add(n.id), (crecio = true));
  }
  return out;
}

export function PasoMapa({ tiendaId, onSiguiente }: { tiendaId: string; onSiguiente: () => void }) {
  const [mapa, setMapa] = useState<Mapa | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [guardando, setGuardando] = useState(false);

  useEffect(() => {
    get<Mapa>(`/tiendas/${tiendaId}/mapa`).then(setMapa).catch((e) => setError(e.message));
  }, [tiendaId]);

  const filas = useMemo(() => (mapa ? enOrden(mapa.nodos) : []), [mapa]);

  if (!mapa) return <div className="paso">{error ? <p className="paso-error">{error}</p> : <p>Armando la propuesta…</p>}</div>;

  const cambiar = (id: string, cambios: Partial<MapaNodo>) =>
    setMapa((m) => m && { ...m, nodos: m.nodos.map((n) => (n.id === id ? { ...n, ...cambios } : n)) });

  const raiz = mapa.nodos.find((n) => n.padre === null)!;

  function agregarAgrupador() {
    setMapa((m) => {
      if (!m) return m;
      let k = 1;
      while (m.nodos.some((n) => n.id === `GRUPO-${k}`)) k++;
      const nuevo: MapaNodo = {
        id: `GRUPO-${k}`, nombre: `Agrupador ${k}`, nombre_simple: `Transformador ${k}`, tipo: "transformador",
        padre: raiz.id, categoria: null, tablero: null, punto: null, incluir: true, factor_kw: null,
      };
      return { ...m, nodos: [...m.nodos, nuevo] };
    });
  }

  function quitarAgrupador(id: string) {
    setMapa((m) => {
      if (!m) return m;
      const quitado = m.nodos.find((n) => n.id === id)!;
      return {
        ...m,
        nodos: m.nodos.filter((n) => n.id !== id).map((n) => (n.padre === id ? { ...n, padre: quitado.padre } : n)),
      };
    });
  }

  async function guardar() {
    if (!mapa) return;
    setGuardando(true);
    setError(null);
    try {
      setMapa(await put<Mapa>(`/tiendas/${tiendaId}/mapa`, mapa));
      onSiguiente();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setGuardando(false);
    }
  }

  return (
    <div className="paso">
      <h2>¿Qué alimenta a qué?</h2>
      <p className="paso-ayuda">
        KAREN armó este mapa con los nombres del CSV. Revisa tres cosas: que cada medidor <strong>dependa</strong> del
        tablero correcto, que tenga la <strong>categoría</strong> correcta (con eso se calculan los ahorros) y{" "}
        <strong>excluye</strong> los medidores que miden lo mismo que otro, para no contar dos veces. Si tienes el
        diagrama unifilar a mano, úsalo como guía.
      </p>

      <div className="mapa-tabla-envoltura">
        <table className="tabla-simple mapa-tabla">
          <thead>
            <tr>
              <th>Usar</th>
              <th>Nombre para el gerente</th>
              <th>Tipo</th>
              <th>Categoría</th>
              <th>Depende de</th>
              <th>Unidad</th>
            </tr>
          </thead>
          <tbody>
            {filas.map(({ nodo: n, nivel }) => {
              const esRaiz = n.padre === null;
              const prohibidos = descendientes(mapa.nodos, n.id);
              return (
                <tr key={n.id} className={n.incluir ? undefined : "excluido"}>
                  <td>
                    <input
                      type="checkbox"
                      checked={n.incluir}
                      disabled={esRaiz}
                      aria-label={`Usar ${n.nombre_simple}`}
                      onChange={(e) => cambiar(n.id, { incluir: e.target.checked })}
                    />
                  </td>
                  <td>
                    <div className="mapa-nombre" style={{ paddingLeft: nivel * 18 }}>
                      {nivel > 0 && <span className="mapa-rama">└</span>}
                      <div>
                        <input value={n.nombre_simple} onChange={(e) => cambiar(n.id, { nombre_simple: e.target.value })} />
                        <small>{n.punto ? `Medidor: ${n.punto}` : esRaiz ? "Entrada de energía" : "Sin medidor (agrupador)"}</small>
                      </div>
                      {!n.punto && !esRaiz && (
                        <button className="mapa-quitar" onClick={() => quitarAgrupador(n.id)} aria-label={`Quitar ${n.nombre_simple}`}>
                          ✕
                        </button>
                      )}
                    </div>
                  </td>
                  <td>
                    {esRaiz ? (
                      "—"
                    ) : (
                      <select value={n.tipo} onChange={(e) => cambiar(n.id, { tipo: e.target.value as MapaNodo["tipo"] })}>
                        {TIPOS.map((t) => (
                          <option key={t.valor} value={t.valor}>
                            {t.nombre}
                          </option>
                        ))}
                      </select>
                    )}
                  </td>
                  <td>
                    {esRaiz ? (
                      "—"
                    ) : (
                      <span className="mapa-categoria">
                        <select
                          value={n.categoria ?? ""}
                          onChange={(e) =>
                            cambiar(n.id, {
                              categoria: (e.target.value || null) as MapaNodo["categoria"],
                              categoria_ia: false, // la persona la eligió: ya no es sugerencia de la IA
                            })
                          }
                        >
                          {CATEGORIAS.map((c) => (
                            <option key={c.valor ?? ""} value={c.valor ?? ""}>
                              {c.nombre}
                            </option>
                          ))}
                        </select>
                        {n.categoria_ia && (
                          <span className="origen origen-ia" title="KAREN la dedujo del nombre del medidor: revísala">
                            IA
                          </span>
                        )}
                      </span>
                    )}
                  </td>
                  <td>
                    {esRaiz ? (
                      "—"
                    ) : (
                      <select value={n.padre ?? ""} onChange={(e) => cambiar(n.id, { padre: e.target.value })}>
                        {mapa.nodos
                          .filter((o) => !prohibidos.has(o.id))
                          .map((o) => (
                            <option key={o.id} value={o.id}>
                              {o.nombre_simple}
                            </option>
                          ))}
                      </select>
                    )}
                  </td>
                  <td>
                    {n.punto ? (
                      <select value={n.factor_kw ?? 1} onChange={(e) => cambiar(n.id, { factor_kw: Number(e.target.value) })}>
                        <option value={1}>kW</option>
                        <option value={1000}>MW</option>
                      </select>
                    ) : (
                      "—"
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {error && <p className="paso-error">{error}</p>}
      <div className="paso-acciones">
        <button className="button-secundario" onClick={agregarAgrupador}>
          Agregar agrupador (p. ej. un transformador)
        </button>
        <button onClick={guardar} disabled={guardando}>
          {guardando ? "Guardando…" : "Confirmar mapa y seguir"}
        </button>
      </div>
    </div>
  );
}
