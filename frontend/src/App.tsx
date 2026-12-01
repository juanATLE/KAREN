import { useState } from "react";
import "./App.css";
import { Chat } from "./components/Chat";
import { VistaRecibo } from "./components/VistaRecibo";
import { VistaResumen } from "./components/VistaResumen";
import { VistaUnifilar } from "./components/VistaUnifilar";

const PESTANAS = [
  { id: "resumen", etiqueta: "Resumen" },
  { id: "unifilar", etiqueta: "Tu tienda" },
  { id: "recibo", etiqueta: "Tu recibo" },
] as const;

type PestanaId = (typeof PESTANAS)[number]["id"];

function App() {
  const [pestana, setPestana] = useState<PestanaId>("resumen");

  return (
    <div className="app-shell">
      <header className="app-header">
        <h1 className="app-titulo">Agente de Eficiencia Energética</h1>
        <nav className="app-tabs">
          {PESTANAS.map((p) => (
            <button
              key={p.id}
              className={`app-tab${pestana === p.id ? " activo" : ""}`}
              onClick={() => setPestana(p.id)}
            >
              {p.etiqueta}
            </button>
          ))}
        </nav>
      </header>

      <main className="app-main">
        {pestana === "resumen" && <VistaResumen />}
        {pestana === "unifilar" && <VistaUnifilar />}
        {pestana === "recibo" && <VistaRecibo />}
      </main>

      <Chat />
    </div>
  );
}

export default App;
