import { useApi } from "../../useApi";
import type { HallazgosResponse } from "../../types";
import type { NodoPos } from "./layout";
import { ESTADO_COLORES, type Estado } from "./paleta";

const FORMAS = [
  { simbolo: "◆", texto: "Red eléctrica" },
  { simbolo: "⬡", texto: "Transformador" },
  { simbolo: "▢", texto: "Tablero principal" },
  { simbolo: "●", texto: "Área / equipo" },
];

/** Criterio con el que se asigna cada signo (pipeline/07_unifilar.py y motor/analisis.py). */
const CRITERIO: Record<Estado, string> = {
  rojo: "Participa en un hallazgo urgente (severidad alta).",
  amarillo: "Participa en un hallazgo que conviene revisar pronto (severidad media).",
  verde: "Tiene medidor propio y ningún hallazgo lo involucra.",
  gris: "No tiene medidor propio: su gasto se calcula con lo que cuelga de él.",
};

function Signo({ estado }: { estado: Estado }) {
  const c = ESTADO_COLORES[estado];
  return (
    <span aria-hidden className="infra-leyenda-dot" style={{ background: c.distintivo, color: c.textoDistintivo }}>
      {c.simbolo}
    </span>
  );
}

/** Lista corta de nombres: "A, B y 3 más". */
function lista(nombres: string[], max = 3) {
  if (nombres.length <= max) return nombres.join(", ");
  return `${nombres.slice(0, max).join(", ")} y ${nombres.length - max} más`;
}

export function Leyenda({ nodos }: { nodos: NodoPos[] }) {
  const hallazgos = useApi<HallazgosResponse>("/hallazgos");
  const titulo = (id: string) =>
    hallazgos.tipo === "listo" ? hallazgos.datos.hallazgos.find((h) => h.id === id)?.titulo ?? id : id;

  // Ejemplos tomados de los puntos REALES del diagrama: qué puntos tienen cada signo y por qué hallazgo.
  const enTienda = (e: Estado) => {
    const deEstado = nodos.filter((n) => n.estado === e);
    if (deEstado.length === 0) return null;
    const causas = [...new Set(deEstado.flatMap((n) => n.hallazgos))].map(titulo);
    return { puntos: lista(deEstado.map((n) => n.nombreSimple)), causas };
  };
  const revision = nodos.filter((n) => n.enRevision).map((n) => n.nombreSimple);

  return (
    <section className="infra-leyenda" aria-label="Qué significan los signos del diagrama">
      <h3>¿Qué significan los signos?</h3>
      <ul className="infra-criterios">
        {(Object.keys(CRITERIO) as Estado[]).map((e) => {
          const ej = enTienda(e);
          return (
            <li key={e} className={ej ? undefined : "sin-casos"}>
              <Signo estado={e} />
              <div>
                <strong>{ESTADO_COLORES[e].nombre}</strong>
                <span>{CRITERIO[e]}</span>
                {ej ? (
                  <small>
                    En tu tienda: {ej.puntos}
                    {ej.causas.length > 0 && <> — por {ej.causas.join(" y ").toLowerCase()}</>}
                  </small>
                ) : (
                  <small className="nada">Ningún punto de tu tienda.</small>
                )}
              </div>
            </li>
          );
        })}
        <li className={revision.length ? undefined : "sin-casos"}>
          <span aria-hidden className="infra-leyenda-dot infra-leyenda-revision">⚠</span>
          <div>
            <strong>En revisión</strong>
            <span>Los medidores que cuelgan de este punto suman más que él: alguna pinza mide de más.</span>
            {revision.length ? (
              <small>En tu tienda: {lista(revision)}. Se dibuja ajustado; conviene recalibrar.</small>
            ) : (
              <small className="nada">Ningún punto de tu tienda.</small>
            )}
          </div>
        </li>
      </ul>
      <div className="infra-leyenda-grupo">
        {FORMAS.map((f) => (
          <span key={f.texto} className="infra-leyenda-item">
            <span aria-hidden className="infra-leyenda-simbolo">{f.simbolo}</span> {f.texto}
          </span>
        ))}
        <span className="infra-leyenda-item infra-leyenda-nota">
          tamaño y grosor = soles al mes · toca un punto para ver su detalle
        </span>
      </div>
    </section>
  );
}
