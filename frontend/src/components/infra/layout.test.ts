import { describe, expect, it } from "vitest";
import type { NodoUnifilar } from "../../types";
import { calcularLayout } from "./layout";

function nodo(overrides: Partial<NodoUnifilar> & { id: string }): NodoUnifilar {
  return {
    nombre: overrides.id,
    nombre_simple: overrides.id,
    tipo: "carga",
    padre: null,
    x: 0,
    y: 0,
    estado: "verde",
    tiene_medidor: true,
    capacidad: null,
    consumo_mes_soles: 0,
    hallazgos: [],
    nivel: 0,
    categoria: null,
    consumo_mes_kwh: null,
    pct_total: 0,
    en_revision: false,
    ...overrides,
  } as NodoUnifilar;
}

// Arbol de prueba: RED -> TR1 -> {A (grande), B (chico)}
const ARBOL_SIMPLE: NodoUnifilar[] = [
  nodo({ id: "RED", nivel: 0, padre: null, consumo_mes_soles: 1000, tipo: "acometida" }),
  nodo({ id: "TR1", nivel: 1, padre: "RED", consumo_mes_soles: 1000, tipo: "transformador" }),
  nodo({ id: "A", nivel: 2, padre: "TR1", consumo_mes_soles: 800, tipo: "tablero_general", categoria: "iluminacion" }),
  nodo({ id: "B", nivel: 2, padre: "TR1", consumo_mes_soles: 200, tipo: "tablero_general", categoria: "agua" }),
];

describe("calcularLayout", () => {
  it("devuelve un nodo por cada entrada y un enlace por cada padre-hijo", () => {
    const { nodos, enlaces } = calcularLayout(ARBOL_SIMPLE);
    expect(nodos).toHaveLength(4);
    expect(enlaces).toHaveLength(3); // RED->TR1, TR1->A, TR1->B
  });

  it("ubica cada nivel en su columna fija (x crece con el nivel)", () => {
    const { nodos } = calcularLayout(ARBOL_SIMPLE);
    const porId = Object.fromEntries(nodos.map((n) => [n.id, n]));
    expect(porId.RED.x).toBeLessThan(porId.TR1.x);
    expect(porId.TR1.x).toBeLessThan(porId.A.x);
    expect(porId.A.x).toBe(porId.B.x); // mismo nivel -> misma columna
  });

  it("el grosor de un enlace es proporcional al soles del hijo", () => {
    const { enlaces } = calcularLayout(ARBOL_SIMPLE);
    const aTr1 = enlaces.find((e) => e.id === "TR1->A")!;
    const bTr1 = enlaces.find((e) => e.id === "TR1->B")!;
    // A tiene 4x los soles de B (800 vs 200) -> su grosor tambien debe ser 4x
    expect(aTr1.grosor / bTr1.grosor).toBeCloseTo(4, 1);
  });

  it("nunca dibuja un enlace mas delgado que el minimo legible", () => {
    const arbol = [...ARBOL_SIMPLE, nodo({ id: "C", nivel: 2, padre: "TR1", consumo_mes_soles: 0.01, tipo: "tablero_general" })];
    const { enlaces } = calcularLayout(arbol);
    for (const e of enlaces) expect(e.grosor).toBeGreaterThanOrEqual(2);
  });

  it("apila los enlaces salientes de un padre sin que se superpongan ni crucen", () => {
    const { enlaces } = calcularLayout(ARBOL_SIMPLE);
    const deTr1 = enlaces.filter((e) => e.padreId === "TR1").sort((x, y) => x.y1 - y.y1);
    for (let i = 0; i < deTr1.length - 1; i++) {
      const finActual = deTr1[i].y1 + deTr1[i].grosor / 2;
      const inicioSiguiente = deTr1[i + 1].y1 - deTr1[i + 1].grosor / 2;
      expect(inicioSiguiente).toBeGreaterThanOrEqual(finActual - 0.001);
    }
  });

  it("si el padre esta en_revision, escala los hijos para que su suma calce al dibujar", () => {
    const arbol: NodoUnifilar[] = [
      nodo({ id: "RED", nivel: 0, padre: null, consumo_mes_soles: 1000, tipo: "acometida" }),
      nodo({ id: "P", nivel: 1, padre: "RED", consumo_mes_soles: 100, tipo: "transformador", en_revision: true }),
      nodo({ id: "H1", nivel: 2, padre: "P", consumo_mes_soles: 80, tipo: "tablero_general" }),
      nodo({ id: "H2", nivel: 2, padre: "P", consumo_mes_soles: 80, tipo: "tablero_general" }),
    ];
    const { nodos } = calcularLayout(arbol);
    const porId = Object.fromEntries(nodos.map((n) => [n.id, n]));
    // soles reales se conservan (para las etiquetas)...
    expect(porId.H1.soles).toBe(80);
    expect(porId.H2.soles).toBe(80);
    // ...pero el valor de dibujo se escala para sumar al padre (100)
    expect(porId.H1.solesDibujo + porId.H2.solesDibujo).toBeCloseTo(100, 5);
  });

  it("no escala a los hijos si el padre NO esta en_revision", () => {
    const { nodos } = calcularLayout(ARBOL_SIMPLE);
    const porId = Object.fromEntries(nodos.map((n) => [n.id, n]));
    expect(porId.A.solesDibujo).toBe(800);
    expect(porId.B.solesDibujo).toBe(200);
  });

  it("un grafo vacio no revienta", () => {
    const { nodos, enlaces } = calcularLayout([]);
    expect(nodos).toEqual([]);
    expect(enlaces).toEqual([]);
  });

  it("marca los enlaces hacia un nodo no_medido como punteados", () => {
    const arbol: NodoUnifilar[] = [
      nodo({ id: "RED", nivel: 0, padre: null, consumo_mes_soles: 1000, tipo: "acometida" }),
      nodo({ id: "NM", nivel: 1, padre: "RED", consumo_mes_soles: 200, tipo: "carga", categoria: "no_medido" }),
    ];
    const { enlaces } = calcularLayout(arbol);
    expect(enlaces[0].punteado).toBe(true);
  });
});
