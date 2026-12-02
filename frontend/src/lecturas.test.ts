import { describe, expect, it } from "vitest";
import { lecturaHallazgo, lecturaPerfil24h, lecturaPrecio, lecturaTotalMensual, nombreMes } from "./lecturas";
import type { Evidencia } from "./types";

const MESES = ["2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09"];

function ev(series: { nombre: string; valores: number[] }[], tipo: Evidencia["tipo_grafico"] = "barras"): Evidencia {
  return { tipo_grafico: tipo, titulo: "t", eje_x: MESES, unidad: "", series } as Evidencia;
}

describe("nombreMes", () => {
  it("convierte YYYY-MM a nombre en español", () => {
    expect(nombreMes("2026-09")).toBe("setiembre");
    expect(nombreMes("otro")).toBe("otro");
  });
});

describe("lecturaHallazgo", () => {
  it("pico: identifica el mes del pico y la rama gestionable", () => {
    const l = lecturaHallazgo(
      "pico_19h",
      ev([
        { nombre: "Aire acondicionado", valores: [249.9, 266.6, 243.0, 296.7, 255.2, 235.0] },
        { nombre: "Iluminación y otros", valores: [143.8, 143.9, 146.9, 146.6, 144.3, 144.5] },
      ]),
    )!;
    expect(l.queMuestra).toContain("julio");
    expect(l.queSignifica).toContain("Iluminación y otros casi no cambia");
    expect(l.queSignifica).toContain("Aire acondicionado varía");
  });

  it("potencia contratada: calcula el % de uso del peor mes", () => {
    const l = lecturaHallazgo(
      "potencia_contratada",
      ev([
        { nombre: "Demanda máxima", valores: [614.91, 644.48, 667.9, 644.48, 628.87, 676.52] },
        { nombre: "Contratada", valores: [686, 686, 686, 686, 686, 686] },
      ]),
    )!;
    expect(l.queMuestra).toContain("setiembre");
    expect(l.queMuestra).toContain("99%");
    expect(l.queSignifica).toContain("recargo");
  });

  it("precio: detecta el mes del salto y cuántas veces subió", () => {
    const l = lecturaPrecio(MESES, [38.59, 39.15, 39.2, 103.85, 110.67, 127.52]);
    expect(l.queMuestra).toContain("julio");
    expect(l.queMuestra).toMatch(/3[.,]3 veces/);
  });

  it("categoría desconocida o sin datos devuelve null", () => {
    expect(lecturaHallazgo("otra", ev([{ nombre: "x", valores: [1, 2, 3, 4, 5, 6] }]))).toBeNull();
    expect(lecturaHallazgo("reactiva", { ...ev([]), series: [] })).toBeNull();
  });
});

describe("lecturaTotalMensual", () => {
  it("detecta que el recibo sube por precio cuando el consumo baja", () => {
    const l = lecturaTotalMensual([
      { mes: "2026-04", total_soles: 100000, energia_mwh: 300 },
      { mes: "2026-09", total_soles: 190000, energia_mwh: 282 },
    ])!;
    expect(l.queMuestra).toContain("+90%");
    expect(l.queMuestra).toContain("bajó");
    expect(l.queSignifica).toContain("viene del precio");
  });
});

describe("lecturaPerfil24h", () => {
  it("avisa cuando el pico cae en hora punta", () => {
    const horas = Array.from({ length: 24 }, (_, i) => i);
    const kw = horas.map((h) => (h === 19 ? 100 : 20));
    const l = lecturaPerfil24h(horas, kw)!;
    expect(l.queMuestra).toContain("19:00");
    expect(l.queSignifica).toContain("dentro de la hora punta");
  });

  it("detecta carga sostenida en hora punta aunque el máximo sea de día", () => {
    const horas = Array.from({ length: 24 }, (_, i) => i);
    // Meseta de 9 a 21 h, máximo a las 10 h (como el tablero real de aire acondicionado).
    const kw = horas.map((h) => (h === 10 ? 255 : h >= 9 && h <= 21 ? 245 : 2));
    const l = lecturaPerfil24h(horas, kw)!;
    expect(l.queSignifica).toContain("sigue en 245 kW");
    expect(l.queHacer).toContain("entre 6 y 11 pm");
    expect(l.queHacer).not.toContain("se comporta bien");
  });

  it("marca equipos que nunca se apagan", () => {
    const horas = Array.from({ length: 24 }, (_, i) => i);
    const kw = horas.map((h) => (h === 10 ? 1.6 : 1.4));
    const l = lecturaPerfil24h(horas, kw)!;
    expect(l.queSignifica).toContain("nunca se apagan");
  });
});
