import { useCallback, useEffect, useState } from "react";
import "./App.css";
import "./multitienda.css";
import { TIENDA_DEMO, borrar, get, setTiendaActual } from "./api";
import { Chat } from "./components/Chat";
import { AsistenteTienda } from "./components/nueva/AsistenteTienda";
import { VistaRecibo } from "./components/VistaRecibo";
import { VistaResumen } from "./components/VistaResumen";
import { VistaUnifilar } from "./components/VistaUnifilar";
import { IconBasura, IconRecibo, IconResumen, IconTienda, LogoKaren } from "./icons";
import type { Tienda } from "./types";

const PESTANAS = [
  { id: "resumen", etiqueta: "Resumen", Icono: IconResumen },
  { id: "unifilar", etiqueta: "Tu tienda", Icono: IconTienda },
  { id: "recibo", etiqueta: "Tu recibo", Icono: IconRecibo },
] as const;

type PestanaId = (typeof PESTANAS)[number]["id"];
const NUEVA = "__nueva__";

function App() {
  const [pestana, setPestana] = useState<PestanaId>("resumen");
  const [tiendas, setTiendas] = useState<Tienda[]>([]);
  const [tienda, setTienda] = useState(TIENDA_DEMO);
  // null = viendo una tienda lista; "" = asistente para una tienda nueva; id = retomar el asistente
  const [asistente, setAsistente] = useState<string | null>(null);

  const cargarTiendas = useCallback(() => {
    get<{ tiendas: Tienda[] }>("/tiendas")
      .then((r) => setTiendas(r.tiendas))
      .catch(() => setTiendas([]));
  }, []);
  useEffect(cargarTiendas, [cargarTiendas]);

  function elegir(id: string) {
    if (id === NUEVA) {
      setAsistente("");
      return;
    }
    const t = tiendas.find((x) => x.id === id);
    if (t && t.estado !== "lista") {
      setAsistente(id);
      return;
    }
    abrir(id);
  }

  function abrir(id: string) {
    setTiendaActual(id);
    setTienda(id);
    setAsistente(null);
    setPestana("resumen");
    cargarTiendas();
  }

  const enAsistente = asistente !== null;
  // Tienda que se está viendo o editando; la demo nunca se puede eliminar.
  const actual = enAsistente ? asistente : tienda;
  const eliminable = !!actual && actual !== TIENDA_DEMO;

  async function eliminar() {
    if (!actual || actual === TIENDA_DEMO) return;
    const nombre = tiendas.find((t) => t.id === actual)?.config.nombre ?? actual;
    if (!confirm(`¿Eliminar la tienda «${nombre}»?\n\nSe borran sus recibos, su CSV y su análisis. No se puede deshacer.`)) return;
    try {
      await borrar(`/tiendas/${actual}`);
      abrir(TIENDA_DEMO);
    } catch (e) {
      alert((e as Error).message);
    }
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-marca">
          <LogoKaren size={38} title="KAREN · Kernel de Análisis de Redes Eléctricas y Negocio" />
          <span className="app-titulo-bloque">
            <span className="app-titulo">KAREN</span>
            <span className="app-subtitulo">Tu asesora de energía</span>
          </span>
        </div>

        <label className="selector-tienda">
          <span>Tienda</span>
          <select value={enAsistente ? asistente || NUEVA : tienda} onChange={(e) => elegir(e.target.value)}>
            {tiendas.map((t) => (
              <option key={t.id} value={t.id}>
                {t.config.nombre}
                {t.es_demo ? " (demo)" : t.estado !== "lista" ? " (sin terminar)" : ""}
              </option>
            ))}
            <option value={NUEVA}>＋ Agregar una tienda…</option>
          </select>
          {eliminable && (
            <button
              type="button"
              className="boton-eliminar-tienda"
              onClick={eliminar}
              title="Eliminar esta tienda"
              aria-label="Eliminar esta tienda"
            >
              <IconBasura width={17} height={17} />
            </button>
          )}
        </label>

        {!enAsistente && (
          <nav className="app-tabs" aria-label="Secciones">
            {PESTANAS.map((p) => (
              <button
                key={p.id}
                className={`app-tab${pestana === p.id ? " activo" : ""}`}
                onClick={() => setPestana(p.id)}
                aria-current={pestana === p.id ? "page" : undefined}
              >
                <p.Icono />
                {p.etiqueta}
              </button>
            ))}
          </nav>
        )}
      </header>

      <main className="app-main">
        {enAsistente ? (
          <AsistenteTienda
            key={asistente || "nueva"}
            tiendaId={asistente || null}
            onCancelar={() => {
              setAsistente(null);
              cargarTiendas();
            }}
            onLista={abrir}
          />
        ) : (
          <div key={tienda}>
            {pestana === "resumen" && <VistaResumen />}
            {pestana === "unifilar" && <VistaUnifilar />}
            {pestana === "recibo" && <VistaRecibo />}
          </div>
        )}
      </main>

      <Chat key={tienda} />
    </div>
  );
}

export default App;
