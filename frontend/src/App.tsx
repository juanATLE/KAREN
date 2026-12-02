import { useState } from "react";
import "./App.css";
import { Chat } from "./components/Chat";
import { VistaRecibo } from "./components/VistaRecibo";
import { VistaResumen } from "./components/VistaResumen";
import { VistaUnifilar } from "./components/VistaUnifilar";
import { IconKaren, IconRecibo, IconResumen, IconTienda } from "./icons";

const PESTANAS = [
  { id: "resumen", etiqueta: "Resumen", Icono: IconResumen },
  { id: "unifilar", etiqueta: "Tu tienda", Icono: IconTienda },
  { id: "recibo", etiqueta: "Tu recibo", Icono: IconRecibo },
] as const;

type PestanaId = (typeof PESTANAS)[number]["id"];

function App() {
  const [pestana, setPestana] = useState<PestanaId>("resumen");

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="app-marca">
          <span className="app-logo">
            <IconKaren />
          </span>
          <span className="app-titulo-bloque">
            <span className="app-titulo">KAREN</span>
            <span className="app-subtitulo">Tu asesora de energía</span>
          </span>
        </div>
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
      </header>

      <main className="app-main">
        {pestana === "resumen" && <VistaResumen onNavegar={setPestana} />}
        {pestana === "unifilar" && <VistaUnifilar />}
        {pestana === "recibo" && <VistaRecibo />}
      </main>

      <Chat />
    </div>
  );
}

export default App;
