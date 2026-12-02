import type { Lectura } from "../lecturas";
import { IconKaren } from "../icons";

/** Caja "Lectura de KAREN" que acompaña a un gráfico. */
export function LecturaExperta({ lectura, compacta = false }: { lectura: Lectura | null; compacta?: boolean }) {
  if (!lectura) return null;
  return (
    <div className={`lectura${compacta ? " lectura-compacta" : ""}`}>
      <div className="lectura-cabecera">
        <IconKaren width={18} height={18} />
        <span>Lectura de KAREN</span>
        <span className="lectura-rol">ingeniería eléctrica</span>
      </div>
      <dl className="lectura-puntos">
        <div>
          <dt>Qué muestra</dt>
          <dd>{lectura.queMuestra}</dd>
        </div>
        <div>
          <dt>Qué significa</dt>
          <dd>{lectura.queSignifica}</dd>
        </div>
        <div className="lectura-accion">
          <dt>Qué hacer</dt>
          <dd>{lectura.queHacer}</dd>
        </div>
      </dl>
      {lectura.glosario && lectura.glosario.length > 0 && (
        <details className="lectura-glosario">
          <summary>Términos que aparecen aquí</summary>
          <ul>
            {lectura.glosario.map((g) => (
              <li key={g.termino}>
                <strong>{g.termino}:</strong> {g.definicion}
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
