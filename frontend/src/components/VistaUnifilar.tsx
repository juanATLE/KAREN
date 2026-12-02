import { useApi } from "../useApi";
import type { Unifilar } from "../types";
import { Cargando, ErrorVista } from "./EstadoVista";
import { InfraGraph } from "./infra/InfraGraph";

export function VistaUnifilar() {
  const unifilar = useApi<Unifilar>("/unifilar");

  if (unifilar.tipo === "cargando") return <Cargando />;
  if (unifilar.tipo === "error") return <ErrorVista mensaje={unifilar.mensaje} />;

  return <InfraGraph unifilar={unifilar.datos} />;
}
