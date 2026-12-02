import type { components } from "./api-types";

export type Rango = components["schemas"]["Rango"];
export type Resumen = components["schemas"]["Resumen"];
export type Hallazgo = components["schemas"]["Hallazgo"];
export type Evidencia = components["schemas"]["Evidencia"];
export type Unifilar = components["schemas"]["Unifilar"];
export type NodoUnifilar = components["schemas"]["Unifilar"]["nodos"][number];
export type Perfil = components["schemas"]["Perfil"];
export type ReciboMes = components["schemas"]["ReciboMes"];
export type ReciboDetalle = components["schemas"]["ReciboDetalle"];
export type SimularRequest = components["schemas"]["SimularRequest"];
export type SimularResponse = components["schemas"]["SimularResponse"];
export type ChatRequest = components["schemas"]["ChatRequest"];
export type ChatResponse = components["schemas"]["ChatResponse"];

// Tiendas (specs/07-multitienda.md)
export type TiendaConfig = components["schemas"]["TiendaConfig"];
export type Tienda = components["schemas"]["Tienda"];
export type CamposRecibo = components["schemas"]["CamposRecibo"];
export type ReciboExtraido = components["schemas"]["ReciboExtraido"];
export type RecibosExtraidos = components["schemas"]["RecibosExtraidos"];
export type ConsumoPreview = components["schemas"]["ConsumoPreview"];
export type MapaNodo = components["schemas"]["MapaNodo"];
export type Mapa = components["schemas"]["Mapa"];
export type EstadoProceso = components["schemas"]["EstadoProceso"];

export interface HallazgosResponse {
  mock: boolean;
  hallazgos: Hallazgo[];
}

export interface RecibosResponse {
  mock: boolean;
  tc_supuesto: number;
  meses: ReciboMes[];
}
