/** Colores semanticos exactos de specs/06-unifilar-grafo.md. No son decorativos:
 * cada valor tiene un significado y no debe cambiarse sin actualizar la spec. */

export type Categoria =
  | "climatizacion"
  | "iluminacion"
  | "tomacorrientes"
  | "agua"
  | "emergencia"
  | "ventilacion"
  | "no_medido";

export const CATEGORIA_COLORES: Record<Categoria, { relleno: string; borde: string; nombre: string }> = {
  climatizacion: { relleno: "#5DCAA5", borde: "#0F6E56", nombre: "Aire acondicionado" },
  iluminacion: { relleno: "#AFA9EC", borde: "#534AB7", nombre: "Iluminación" },
  tomacorrientes: { relleno: "#ED93B1", borde: "#993556", nombre: "Enchufes y equipos" },
  agua: { relleno: "#85B7EB", borde: "#185FA5", nombre: "Agua y bombas" },
  emergencia: { relleno: "#F0997B", borde: "#993C1D", nombre: "Respaldo y emergencia" },
  ventilacion: { relleno: "#97C459", borde: "#3B6D11", nombre: "Ventilación" },
  no_medido: { relleno: "#D3D1C7", borde: "#888780", nombre: "Sin medidor" },
};

/** Rombo y hexagono (acometida/transformador): son infraestructura, no consumo. */
export const COLOR_INFRAESTRUCTURA = { relleno: "#5F5E5A", texto: "#F1EFE8" };

export type Estado = "rojo" | "amarillo" | "verde" | "gris";

export const ESTADO_COLORES: Record<Estado, { anillo: string | null; distintivo: string; textoDistintivo: string; simbolo: string; nombre: string }> = {
  rojo: { anillo: "#E24B4A", distintivo: "#E24B4A", textoDistintivo: "#3A0A0A", simbolo: "!", nombre: "Ahorro alto" },
  amarillo: { anillo: "#EF9F27", distintivo: "#EF9F27", textoDistintivo: "#412402", simbolo: "!", nombre: "Revisar" },
  verde: { anillo: null, distintivo: "#97C459", textoDistintivo: "#173404", simbolo: "✓", nombre: "Normal" },
  gris: { anillo: null, distintivo: "#888780", textoDistintivo: "#2B2A27", simbolo: "?", nombre: "Sin medidor propio" },
};

export function colorCategoria(categoria: Categoria | null): { relleno: string; borde: string; nombre: string } {
  if (categoria == null) return { relleno: COLOR_INFRAESTRUCTURA.relleno, borde: COLOR_INFRAESTRUCTURA.relleno, nombre: "Infraestructura" };
  return CATEGORIA_COLORES[categoria];
}
