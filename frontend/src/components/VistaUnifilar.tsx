import { useState } from "react";
import { useApi } from "../useApi";
import type { NodoUnifilar, Perfil, Unifilar } from "../types";
import { Cargando, ErrorVista, MockBadge } from "./EstadoVista";
import { EstadoDot } from "./Badge";

const API_BASE = import.meta.env.VITE_API ?? "http://localhost:8000/api";
const API_ORIGIN = API_BASE.replace(/\/api\/?$/, "");

function formatSoles(n: number) {
  return `S/ ${n.toLocaleString("es-PE", { maximumFractionDigits: 0 })}`;
}

function PanelNodo({ nodo }: { nodo: NodoUnifilar }) {
  const perfil = useApi<Perfil>(`/tableros/${nodo.id}/perfil`);
  return (
    <aside className="unifilar-panel">
      <h3>{nodo.nombre_simple}</h3>
      <p className="unifilar-panel-nombre">{nodo.nombre}</p>
      <p>
        <EstadoDot estado={nodo.estado} />{" "}
        {nodo.capacidad && <>Capacidad: {nodo.capacidad} · </>}
        {nodo.consumo_mes_soles != null
          ? `Consumo del mes: ${formatSoles(nodo.consumo_mes_soles)}`
          : "Sin consumo asignado todavía"}
      </p>
      {nodo.hallazgos.length > 0 && (
        <p>Hallazgos relacionados: {nodo.hallazgos.join(", ")}</p>
      )}
      {perfil.tipo === "cargando" && <Cargando />}
      {perfil.tipo === "error" && <ErrorVista mensaje={perfil.mensaje} />}
      {perfil.tipo === "listo" && (
        <p className="unifilar-panel-nota">
          Perfil 24h disponible ({perfil.datos.perfil_24h.horas.length} horas) — gráfico pendiente de diseño.
        </p>
      )}
    </aside>
  );
}

export function VistaUnifilar() {
  const unifilar = useApi<Unifilar>("/unifilar");
  const [seleccionado, setSeleccionado] = useState<NodoUnifilar | null>(null);

  if (unifilar.tipo === "cargando") return <Cargando />;
  if (unifilar.tipo === "error") return <ErrorVista mensaje={unifilar.mensaje} />;

  const { imagen_url, ancho, alto, nodos, mock } = unifilar.datos;
  const imgSrc = imagen_url.startsWith("http") ? imagen_url : `${API_ORIGIN}${imagen_url}`;

  return (
    <section className="unifilar-layout">
      <div className="unifilar-imagen-wrap" style={{ aspectRatio: `${ancho} / ${alto}` }}>
        <MockBadge mock={mock} />
        <img src={imgSrc} alt="Diagrama unifilar de la tienda" className="unifilar-imagen" />
        {nodos.map((n) => (
          <button
            key={n.id}
            className={`unifilar-nodo unifilar-nodo-${n.estado}${seleccionado?.id === n.id ? " activo" : ""}`}
            style={{ left: `${(n.x / ancho) * 100}%`, top: `${(n.y / alto) * 100}%` }}
            onClick={() => setSeleccionado(n)}
            title={n.nombre_simple}
            aria-label={n.nombre_simple}
          />
        ))}
      </div>
      {seleccionado ? (
        <PanelNodo nodo={seleccionado} />
      ) : (
        <aside className="unifilar-panel unifilar-panel-vacio">
          Haz click en un punto del diagrama para ver su detalle.
        </aside>
      )}
    </section>
  );
}
