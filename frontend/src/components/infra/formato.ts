/** "S/ 21,7 mil", coma decimal, sin decimales si >= 100 mil (specs/06). */
export function formatoSoles(soles: number): string {
  const n = Math.round(soles);
  const signo = n < 0 ? "-" : "";
  const abs = Math.abs(n);
  if (abs >= 100_000) return `${signo}S/ ${Math.round(abs / 1000)} mil`;
  if (abs >= 1000) return `${signo}S/ ${(abs / 1000).toFixed(1).replace(".", ",")} mil`;
  return `${signo}S/ ${abs.toLocaleString("es-PE")}`;
}
