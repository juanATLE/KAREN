import { ESTADO_COLORES } from "./paleta";

const FORMAS = [
  { simbolo: "◆", texto: "Red eléctrica" },
  { simbolo: "⬡", texto: "Transformador" },
  { simbolo: "▢", texto: "Tablero principal" },
  { simbolo: "●", texto: "Área / equipo" },
];

export function Leyenda() {
  return (
    <div className="infra-leyenda">
      <div className="infra-leyenda-grupo">
        {FORMAS.map((f) => (
          <span key={f.texto} className="infra-leyenda-item">
            <span aria-hidden className="infra-leyenda-simbolo">{f.simbolo}</span> {f.texto}
          </span>
        ))}
        <span className="infra-leyenda-item infra-leyenda-nota">tamaño y grosor = soles al mes</span>
      </div>
      <div className="infra-leyenda-grupo">
        {(Object.entries(ESTADO_COLORES) as [keyof typeof ESTADO_COLORES, (typeof ESTADO_COLORES)[keyof typeof ESTADO_COLORES]][]).map(([key, c]) => (
          <span key={key} className="infra-leyenda-item">
            <span aria-hidden className="infra-leyenda-dot" style={{ background: c.distintivo, color: c.textoDistintivo }}>
              {c.simbolo}
            </span>{" "}
            {c.nombre}
          </span>
        ))}
      </div>
    </div>
  );
}
