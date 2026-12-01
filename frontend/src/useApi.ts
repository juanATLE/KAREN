import { useEffect, useRef, useState } from "react";
import { get } from "./api";

type Estado<T> =
  | { tipo: "cargando" }
  | { tipo: "error"; mensaje: string }
  | { tipo: "listo"; datos: T };

/** Carga un endpoint y expone su estado (cargando/error/listo), re-fetch si `path` cambia. */
export function useApi<T>(path: string | null): Estado<T> {
  const [estado, setEstado] = useState<Estado<T>>({ tipo: "cargando" });
  const vivo = useRef(true);

  useEffect(() => {
    vivo.current = true;
    if (!path) return;
    setEstado({ tipo: "cargando" });
    get<T>(path)
      .then((datos) => vivo.current && setEstado({ tipo: "listo", datos }))
      .catch(() => vivo.current && setEstado({ tipo: "error", mensaje: "No pudimos cargar, reintenta" }));
    return () => {
      vivo.current = false;
    };
  }, [path]);

  return estado;
}
