import type { NodoUnifilar } from "../../types";

export const ANCHO_VIEWBOX = 760;
const COL_X_PCT = [0.08, 0.3, 0.52, 0.72];
const FILA_ALTO = 56;
const GAP_GRUPO = 20;
const MARGEN_SUP = 24;
const MARGEN_INF = 24;
const GROSOR_MAX = 28;
const GROSOR_MIN = 2;

export interface NodoPos {
  id: string;
  x: number;
  y: number;
  nivel: number;
  tipo: string;
  categoria: string | null;
  estado: "rojo" | "amarillo" | "verde" | "gris";
  nombre: string;
  nombreSimple: string;
  soles: number;
  solesDibujo: number;
  pctTotal: number;
  tamano: number;
  enRevision: boolean;
  tieneMedidor: boolean;
  padre: string | null;
  hallazgos: string[];
}

export interface EnlacePos {
  id: string;
  padreId: string;
  hijoId: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  grosor: number;
  categoria: string | null;
  punteado: boolean;
}

export interface LayoutResultado {
  nodos: NodoPos[];
  enlaces: EnlacePos[];
  ancho: number;
  alto: number;
}

function soles(n: NodoUnifilar): number {
  return n.consumo_mes_soles ?? 0;
}

/** Tamano visual del nodo segun su nivel (specs/06-unifilar-grafo.md § Forma). */
function tamanoDe(nivel: number, solesDibujo: number, maxNivel2: number): number {
  if (nivel === 0) return 32;
  if (nivel === 1) return 40;
  if (nivel === 2) {
    if (maxNivel2 <= 0) return 28;
    const t = 28 + (56 - 28) * Math.sqrt(Math.max(solesDibujo, 0) / maxNivel2);
    return Math.min(56, Math.max(28, t));
  }
  const r = 6 + 2.2 * Math.sqrt(Math.max(solesDibujo, 0) / 1000);
  return Math.min(30, r);
}

/**
 * Calcula un layout de 4 columnas (una por `nivel`) a partir de la lista plana
 * de nodos del contrato. Funcion pura: misma entrada -> misma salida, sin
 * tocar el DOM ni animar nada (specs/06-unifilar-grafo.md).
 */
export function calcularLayout(nodosIn: NodoUnifilar[]): LayoutResultado {
  if (nodosIn.length === 0) {
    return { nodos: [], enlaces: [], ancho: ANCHO_VIEWBOX, alto: MARGEN_SUP + MARGEN_INF };
  }

  const porId = new Map(nodosIn.map((n) => [n.id, n]));
  const hijosDe = new Map<string, NodoUnifilar[]>();
  for (const n of nodosIn) {
    if (n.padre == null) continue;
    if (!hijosDe.has(n.padre)) hijosDe.set(n.padre, []);
    hijosDe.get(n.padre)!.push(n);
  }
  for (const arr of hijosDe.values()) arr.sort((a, b) => soles(b) - soles(a));

  const raiz = nodosIn.find((n) => n.padre == null);
  if (!raiz) {
    return { nodos: [], enlaces: [], ancho: ANCHO_VIEWBOX, alto: MARGEN_SUP + MARGEN_INF };
  }

  // 1) soles "para dibujo": si un padre esta en_revision, sus hijos se
  // escalan proporcionalmente para que su suma cuadre con el padre (el
  // numero real se sigue mostrando en las etiquetas, solo el dibujo cambia).
  const solesDibujo = new Map<string, number>();
  for (const n of nodosIn) solesDibujo.set(n.id, soles(n));
  for (const n of nodosIn) {
    if (!n.en_revision) continue;
    const hijos = hijosDe.get(n.id) ?? [];
    const suma = hijos.reduce((s, h) => s + (solesDibujo.get(h.id) ?? 0), 0);
    const propio = soles(n);
    if (suma > 0 && propio > 0 && suma > propio) {
      const factor = propio / suma;
      for (const h of hijos) solesDibujo.set(h.id, (solesDibujo.get(h.id) ?? 0) * factor);
    }
  }

  // 2) y de las hojas en orden de recorrido, agrupadas por padre con
  // separacion extra entre grupos.
  const leafOrder: NodoUnifilar[] = [];
  function dfsLeaves(id: string) {
    const hijos = hijosDe.get(id) ?? [];
    if (hijos.length === 0) {
      const nodo = porId.get(id);
      if (nodo && nodo.id !== raiz.id) leafOrder.push(nodo);
      return;
    }
    for (const h of hijos) dfsLeaves(h.id);
  }
  dfsLeaves(raiz.id);
  // raiz sin hijos (grafo de un solo nodo): se trata a si misma como hoja
  if (leafOrder.length === 0) leafOrder.push(raiz);

  const y = new Map<string, number>();
  let yAcum = MARGEN_SUP;
  let padreAnterior: string | null | undefined;
  for (const hoja of leafOrder) {
    if (padreAnterior !== undefined && hoja.padre !== padreAnterior) yAcum += GAP_GRUPO;
    y.set(hoja.id, yAcum + FILA_ALTO / 2);
    yAcum += FILA_ALTO;
    padreAnterior = hoja.padre;
  }
  const altoHojas = yAcum;

  // 3) y de cada padre = promedio de sus hijos (post-order, memoizado).
  function yDe(id: string): number {
    const existente = y.get(id);
    if (existente !== undefined) return existente;
    const hijos = hijosDe.get(id) ?? [];
    const val = hijos.length === 0 ? MARGEN_SUP : hijos.reduce((s, h) => s + yDe(h.id), 0) / hijos.length;
    y.set(id, val);
    return val;
  }
  for (const n of nodosIn) yDe(n.id);

  // 4) tamanos: el maximo de los tablero_general sirve para normalizar su alto.
  const maxNivel2 = Math.max(
    1,
    ...nodosIn.filter((n) => n.nivel === 2).map((n) => solesDibujo.get(n.id) ?? 0),
  );
  const maxSolesGlobal = Math.max(1, ...nodosIn.map((n) => soles(n)));

  const nodos: NodoPos[] = nodosIn.map((n) => ({
    id: n.id,
    x: COL_X_PCT[Math.min(n.nivel, COL_X_PCT.length - 1)] * ANCHO_VIEWBOX,
    y: yDe(n.id),
    nivel: n.nivel,
    tipo: n.tipo,
    categoria: n.categoria,
    estado: n.estado,
    nombre: n.nombre,
    nombreSimple: n.nombre_simple,
    soles: soles(n),
    solesDibujo: solesDibujo.get(n.id) ?? 0,
    pctTotal: n.pct_total,
    tamano: tamanoDe(n.nivel, solesDibujo.get(n.id) ?? 0, maxNivel2),
    enRevision: n.en_revision,
    tieneMedidor: n.tiene_medidor,
    padre: n.padre,
    hallazgos: n.hallazgos,
  }));
  const posPorId = new Map(nodos.map((n) => [n.id, n]));

  // 5) enlaces: grosor proporcional al soles "de dibujo" del hijo, apilados
  // en el borde del padre en el mismo orden que sus hijos (sin cruces).
  const enlaces: EnlacePos[] = [];
  for (const [padreId, hijos] of hijosDe) {
    const padre = posPorId.get(padreId);
    if (!padre) continue;
    const grosores = hijos.map((h) => Math.max(GROSOR_MIN, (solesDibujo.get(h.id) ?? 0) / maxSolesGlobal * GROSOR_MAX));
    const totalGrosor = grosores.reduce((a, b) => a + b, 0);
    let cursor = padre.y - totalGrosor / 2;
    hijos.forEach((h, i) => {
      const hijo = posPorId.get(h.id);
      if (!hijo) return;
      const grosor = grosores[i];
      const yOrigen = cursor + grosor / 2;
      cursor += grosor;
      enlaces.push({
        id: `${padreId}->${h.id}`,
        padreId,
        hijoId: h.id,
        x1: padre.x + padre.tamano / 2,
        y1: yOrigen,
        x2: hijo.x - hijo.tamano / 2,
        y2: hijo.y,
        grosor,
        categoria: hijo.categoria,
        punteado: hijo.categoria === "no_medido",
      });
    });
  }

  return { nodos, enlaces, ancho: ANCHO_VIEWBOX, alto: altoHojas + MARGEN_INF };
}
