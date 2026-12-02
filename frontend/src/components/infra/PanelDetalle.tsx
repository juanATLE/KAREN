import { Line, LineChart, ReferenceArea, ResponsiveContainer, XAxis, YAxis } from "recharts";
import { useApi } from "../../useApi";
import type { Hallazgo, Perfil } from "../../types";
import { Cargando, ErrorVista } from "../EstadoVista";
import { formatoSoles } from "./formato";
import type { NodoPos } from "./layout";
import { ESTADO_COLORES } from "./paleta";
import { LecturaExperta } from "../LecturaExperta";
import { lecturaPerfil24h } from "../../lecturas";

const FRASE_ESTADO: Record<string, string> = {
  rojo: "Este punto tiene un ahorro importante sin aprovechar.",
  amarillo: "Vale la pena revisar este punto pronto.",
  verde: "Este punto está funcionando con normalidad.",
  gris: "No tiene medidor propio: su gasto se calcula con lo que cuelga de él.",
};

export function PanelDetalle({ nodo, onCerrar }: { nodo: NodoPos; onCerrar: () => void }) {
  const hallazgos = useApi<{ mock: boolean; hallazgos: Hallazgo[] }>("/hallazgos");
  const perfil = useApi<Perfil>(`/tableros/${nodo.id}/perfil`);
  const relacionados =
    hallazgos.tipo === "listo" ? hallazgos.datos.hallazgos.filter((h) => nodo.hallazgos.includes(h.id)) : [];

  return (
    <aside className="infra-panel" aria-label={`Detalle de ${nodo.nombreSimple}`}>
      <button className="infra-panel-cerrar" onClick={onCerrar} aria-label="Cerrar">
        ✕
      </button>
      <h3>{nodo.nombreSimple}</h3>
      <p className="infra-panel-tecnico">{nodo.nombre}</p>

      <dl className="infra-panel-cifras">
        <div>
          <dt>Gasto al mes</dt>
          <dd>{formatoSoles(nodo.soles)}</dd>
        </div>
        <div>
          <dt>% del total de la tienda</dt>
          <dd>{nodo.pctTotal.toFixed(1)}%</dd>
        </div>
      </dl>

      <p className="infra-panel-estado">
        <span className="infra-leyenda-dot" style={{ background: ESTADO_COLORES[nodo.estado].distintivo, color: ESTADO_COLORES[nodo.estado].textoDistintivo }}>
          {ESTADO_COLORES[nodo.estado].simbolo}
        </span>{" "}
        {FRASE_ESTADO[nodo.estado]}
        {nodo.enRevision && " (ojo: la medición de este punto no cuadra del todo, está en revisión.)"}
      </p>

      {hallazgos.tipo === "cargando" && <Cargando />}
      {hallazgos.tipo === "error" && <ErrorVista mensaje={hallazgos.mensaje} />}
      {hallazgos.tipo === "listo" && relacionados.length > 0 && (
        <div className="infra-panel-hallazgos">
          <h4>Hallazgos de este punto</h4>
          {relacionados.map((h) => (
            <div key={h.id} className="infra-panel-hallazgo">
              <strong>{h.titulo}</strong>
              {h.ahorro_anual_soles && (
                <p>
                  Ahorro: {formatoSoles(h.ahorro_anual_soles.min)}–{formatoSoles(h.ahorro_anual_soles.max)} al año
                </p>
              )}
              <p className="infra-panel-accion">{h.accion.que}</p>
            </div>
          ))}
        </div>
      )}

      <h4>Cómo consume en el día</h4>
      {perfil.tipo === "cargando" && <Cargando />}
      {perfil.tipo === "error" && <ErrorVista mensaje={perfil.mensaje} />}
      {perfil.tipo === "listo" && (
        <ResponsiveContainer width="100%" height={140}>
          <LineChart data={perfil.datos.perfil_24h.horas.map((h, i) => ({
            hora: h,
            kw: perfil.datos.perfil_24h.laborable[i],
          }))} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
            <ReferenceArea x1={18} x2={23} fill="var(--series-1)" fillOpacity={0.12} />
            <XAxis dataKey="hora" tick={{ fill: "var(--text-muted)", fontSize: 10 }} stroke="var(--axis)" />
            <YAxis tick={{ fill: "var(--text-muted)", fontSize: 10 }} stroke="var(--axis)" width={32} />
            <Line type="monotone" dataKey="kw" stroke="var(--series-1)" strokeWidth={2} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      )}
      <p className="infra-panel-nota">Franja sombreada: hora punta (6–11 pm), la más cara del día.</p>
      {perfil.tipo === "listo" && perfil.datos.mock && (
        <p className="infra-panel-nota">
          Este punto no tiene medidor propio: la curva es solo un ejemplo y no la interpretamos.
        </p>
      )}
      {perfil.tipo === "listo" && !perfil.datos.mock && (
        <LecturaExperta
          compacta
          lectura={lecturaPerfil24h(perfil.datos.perfil_24h.horas, perfil.datos.perfil_24h.laborable)}
        />
      )}
    </aside>
  );
}
