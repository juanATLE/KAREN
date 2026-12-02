import { useEffect, useState } from "react";
import { get, put, subir } from "../../api";
import type { CamposRecibo, ReciboExtraido, RecibosExtraidos } from "../../types";

type Clave = keyof CamposRecibo;

const CAMPOS: { clave: Clave; etiqueta: string; ayuda?: string; texto?: boolean; obligatorio?: boolean }[] = [
  { clave: "mes", etiqueta: "Mes", ayuda: "AAAA-MM", texto: true, obligatorio: true },
  { clave: "total_soles", etiqueta: "Total a pagar (S/)", obligatorio: true },
  { clave: "energia_total_mwh", etiqueta: "Energía del mes (MWh)", obligatorio: true },
  { clave: "precio_energia_usd_mwh", etiqueta: "Precio energía (US$/MWh)" },
  { clave: "demanda_max_hfp_kw", etiqueta: "Demanda máxima (kW)" },
  { clave: "potencia_contratada_hfp_kw", etiqueta: "Potencia contratada (kW)" },
  { clave: "demanda_coincidente_kw", etiqueta: "Demanda en el pico (kW)" },
  { clave: "demanda_coincidente_fecha", etiqueta: "Fecha y hora del pico", ayuda: "dd/mm/aaaa hh:mm", texto: true },
  { clave: "costo_potencia_soles_kw", etiqueta: "Costo por kW en punta (S/)" },
  { clave: "reactiva_exceso_soles", etiqueta: "Cargo por reactiva (S/)" },
];

const ORIGEN: Record<string, string> = {
  plantilla_kallpa: "Leído exacto (formato Kallpa)",
  ia: "Leído con IA — revisa",
  manual: "Para completar a mano",
};

type Fila = Omit<ReciboExtraido, "campos"> & { valores: Record<string, string> };

function aFila(r: ReciboExtraido): Fila {
  const valores: Record<string, string> = {};
  for (const c of CAMPOS) valores[c.clave] = r.campos[c.clave] == null ? "" : String(r.campos[c.clave]);
  return { ...r, valores };
}

function aRecibo(f: Fila): ReciboExtraido {
  const campos: Record<string, string | number | null> = {};
  for (const c of CAMPOS) {
    const v = f.valores[c.clave].trim();
    campos[c.clave] = v === "" ? null : c.texto ? v : Number(v.replace(",", "."));
  }
  const { valores: _v, ...resto } = f;
  return { ...resto, campos: campos as CamposRecibo };
}

export function PasoRecibos({ tiendaId, onSiguiente }: { tiendaId: string; onSiguiente: () => void }) {
  const [filas, setFilas] = useState<Fila[]>([]);
  const [ocupado, setOcupado] = useState<string | null>("Cargando…");
  const [error, setError] = useState<string | null>(null);
  const [cambios, setCambios] = useState(false);

  useEffect(() => {
    get<RecibosExtraidos>(`/tiendas/${tiendaId}/recibos`)
      .then((r) => setFilas(r.recibos.map(aFila)))
      .catch((e) => setError(e.message))
      .finally(() => setOcupado(null));
  }, [tiendaId]);

  async function cargar(archivos: FileList | null) {
    if (!archivos || archivos.length === 0) return;
    setOcupado(`Leyendo ${archivos.length} recibo${archivos.length > 1 ? "s" : ""}…`);
    setError(null);
    try {
      if (cambios) await guardar(false);
      const r = await subir<RecibosExtraidos>(`/tiendas/${tiendaId}/recibos`, "archivos", Array.from(archivos));
      setFilas(r.recibos.map(aFila));
      setCambios(false);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setOcupado(null);
    }
  }

  async function guardar(seguir: boolean) {
    setOcupado("Guardando…");
    setError(null);
    try {
      const r = await put<RecibosExtraidos>(`/tiendas/${tiendaId}/recibos`, { recibos: filas.map(aRecibo) });
      setFilas(r.recibos.map(aFila));
      setCambios(false);
      if (seguir && r.recibos.length > 0 && r.recibos.every((x) => x.faltantes.length === 0)) onSiguiente();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setOcupado(null);
    }
  }

  function editar(i: number, clave: string, valor: string) {
    setFilas((fs) => fs.map((f, j) => (j === i ? { ...f, valores: { ...f.valores, [clave]: valor } } : f)));
    setCambios(true);
  }

  function agregarManual() {
    const valores: Record<string, string> = {};
    for (const c of CAMPOS) valores[c.clave] = "";
    setFilas((fs) => [...fs, { archivo: `manual-${fs.length + 1}`, origen: "manual", avisos: [], faltantes: [], valores }]);
    setCambios(true);
  }

  const bloqueantes = filas.filter((f) => f.faltantes.length > 0).length;

  return (
    <div className="paso">
      <h2>Sube tus recibos de luz</h2>
      <p className="paso-ayuda">
        Mientras más meses, mejor (ideal: 6 o más). KAREN lee cada PDF y te muestra lo que entendió:{" "}
        <strong>revísalo contra el recibo</strong> antes de seguir.
      </p>

      <label className={`zona-carga${ocupado ? " ocupada" : ""}`}>
        <input type="file" accept="application/pdf,.pdf" multiple disabled={!!ocupado} onChange={(e) => cargar(e.target.files)} />
        <strong>{ocupado ?? "Elige o arrastra los PDF de tus recibos"}</strong>
        <small>Recibos con formato conocido se leen exacto; los demás, con IA.</small>
      </label>

      {error && <p className="paso-error">{error}</p>}

      <div className="recibos-lista">
        {filas.map((f, i) => (
          <article key={f.archivo} className={`recibo-tarjeta${f.faltantes.length ? " incompleto" : ""}`}>
            <header>
              <strong>{f.valores.mes || "Mes sin identificar"}</strong>
              <span className={`origen origen-${f.origen}`}>{ORIGEN[f.origen]}</span>
              <small>{f.archivo}</small>
            </header>
            <div className="recibo-campos">
              {CAMPOS.map((c) => (
                <label key={c.clave} className={f.faltantes.includes(c.clave) ? "falta" : undefined}>
                  <span>
                    {c.etiqueta}
                    {c.obligatorio && <span className="obligatorio"> *</span>}
                  </span>
                  <input
                    value={f.valores[c.clave]}
                    inputMode={c.texto ? "text" : "decimal"}
                    placeholder={c.ayuda ?? ""}
                    onChange={(e) => editar(i, c.clave, e.target.value)}
                  />
                </label>
              ))}
            </div>
            {f.avisos.length > 0 && (
              <ul className="recibo-avisos">
                {f.avisos.map((a) => (
                  <li key={a}>{a}</li>
                ))}
              </ul>
            )}
          </article>
        ))}
      </div>

      <div className="paso-acciones">
        <button className="button-secundario" onClick={agregarManual} disabled={!!ocupado}>
          Agregar un mes a mano
        </button>
        {cambios && (
          <button className="button-secundario" onClick={() => guardar(false)} disabled={!!ocupado}>
            Guardar cambios
          </button>
        )}
        <button onClick={() => guardar(true)} disabled={!!ocupado || filas.length === 0}>
          {bloqueantes > 0 ? `Completa ${bloqueantes} recibo${bloqueantes > 1 ? "s" : ""} (campos con *)` : "Confirmar recibos y seguir"}
        </button>
      </div>
    </div>
  );
}
