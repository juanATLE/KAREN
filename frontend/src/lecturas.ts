/**
 * Lecturas técnicas de KAREN: convierten los datos de cada gráfico en una
 * explicación con criterio de ingeniería eléctrica, en lenguaje de gerente.
 *
 * Todas las cifras salen de los datos del gráfico (nada inventado). Los valores
 * de referencia del sector (hora punta 18–23 h, umbral de reactiva del 30 %,
 * factor de potencia ~0.96, estiaje may–nov) son generales, no de la tienda.
 *
 * Funciones puras: se testean en lecturas.test.ts.
 */
import type { Evidencia } from "./types";

export interface Lectura {
  /** Qué se ve en el gráfico, con las cifras clave. */
  queMuestra: string;
  /** Interpretación técnica, explicada simple. */
  queSignifica: string;
  /** Recomendación concreta. */
  queHacer: string;
  /** Términos técnicos que aparecen, con definición de una línea. */
  glosario?: { termino: string; definicion: string }[];
}

const MESES = [
  "enero", "febrero", "marzo", "abril", "mayo", "junio",
  "julio", "agosto", "setiembre", "octubre", "noviembre", "diciembre",
];

/** "2026-09" -> "setiembre". Si no tiene ese formato, lo devuelve tal cual. */
export function nombreMes(etiqueta: string): string {
  const m = /^\d{4}-(\d{2})$/.exec(etiqueta);
  if (!m) return etiqueta;
  return MESES[Number(m[1]) - 1] ?? etiqueta;
}

export function num(n: number, decimales = 0): string {
  return n.toLocaleString("es-PE", { minimumFractionDigits: decimales, maximumFractionDigits: decimales });
}

const soles = (n: number) => `S/ ${num(n)}`;

function idxMax(v: number[]) {
  return v.reduce((best, x, i) => (x > v[best] ? i : best), 0);
}
function idxMin(v: number[]) {
  return v.reduce((best, x, i) => (x < v[best] ? i : best), 0);
}
function limpios(v: (number | null)[]): number[] {
  return v.map((x) => x ?? 0);
}

const HORA_PUNTA = { termino: "Hora punta", definicion: "De 6 a 11 pm. La red está más exigida y la potencia que pides en esa franja es la que más pagas." };
const POTENCIA = { termino: "Potencia (kW)", definicion: "Cuánta electricidad pides en un instante. La energía (kWh) es cuánta usas en total." };

// ---------------------------------------------------------------------------
// Lecturas por categoría de hallazgo
// ---------------------------------------------------------------------------

function lecturaPico(ev: Evidencia): Lectura {
  const series = ev.series.map((s) => ({ nombre: s.nombre, v: limpios(s.valores) }));
  const totales = ev.eje_x.map((_, i) => series.reduce((acc, s) => acc + (s.v[i] ?? 0), 0));
  const iMax = idxMax(totales);
  const mayor = [...series].sort((a, b) => b.v[iMax] - a.v[iMax])[0];
  const pctMayor = (mayor.v[iMax] / totales[iMax]) * 100;
  // La rama que mas varia de mes a mes es la gestionable; la mas estable es carga base.
  const rango = (s: { v: number[] }) => Math.max(...s.v) - Math.min(...s.v);
  const variable = [...series].sort((a, b) => rango(b) - rango(a))[0];
  const estable = [...series].sort((a, b) => rango(a) - rango(b))[0];
  const promEstable = estable.v.reduce((a, b) => a + b, 0) / estable.v.length;

  return {
    queMuestra:
      `Cada barra es lo que pedía cada parte de la tienda en el instante de mayor demanda del mes. ` +
      `El pico más alto fue en ${nombreMes(ev.eje_x[iMax])}: ${num(totales[iMax])} kW, ` +
      `y ${mayor.nombre.toLowerCase()} puso el ${num(pctMayor)}%.`,
    queSignifica:
      `${estable.nombre} casi no cambia (≈${num(promEstable)} kW todos los meses): es carga base, siempre está. ` +
      `${variable.nombre} varía entre ${num(Math.min(...variable.v))} y ${num(Math.max(...variable.v))} kW: ` +
      `esa es la carga que se puede gestionar. Como el pico cae en hora punta, el cargo por potencia se ` +
      `calcula con ese máximo: bastan 15 minutos de pico para pagarlo todo el mes.`,
    queHacer:
      `Escalonar el arranque de los equipos de ${variable.nombre.toLowerCase()} y subir 1–2 °C la temperatura ` +
      `programada entre 6 y 8 pm. El cliente no lo nota y el pico baja.`,
    glosario: [HORA_PUNTA, POTENCIA],
  };
}

function lecturaReactiva(ev: Evidencia): Lectura {
  const v = limpios(ev.series[0]?.valores ?? []);
  const total = v.reduce((a, b) => a + b, 0);
  const iMax = idxMax(v);
  const iMin = idxMin(v);
  return {
    queMuestra:
      `Lo que pagaste cada mes por energía reactiva: entre ${soles(v[iMin])} (${nombreMes(ev.eje_x[iMin])}) ` +
      `y ${soles(v[iMax])} (${nombreMes(ev.eje_x[iMax])}). En total, ${soles(total)} en ${v.length} meses.`,
    queSignifica:
      `Los motores (aire acondicionado, ventiladores, bombas) necesitan energía reactiva para funcionar: ` +
      `no produce trabajo útil pero ocupa los cables. Cuando pasa del 30% de la energía que sí usas ` +
      `(factor de potencia por debajo de ~0.96), se cobra como penalidad. Que el cargo aparezca todos los ` +
      `meses indica que la compensación actual no alcanza.`,
    queHacer:
      `Es un cargo 100% evitable. Pide al electricista revisar el banco de condensadores: etapas quemadas ` +
      `o mal calibradas son la causa más común. Bien ajustado, este cargo baja casi a cero.`,
    glosario: [
      { termino: "Energía reactiva", definicion: "Energía que los motores 'toman prestada' para crear su campo magnético. No hace trabajo, pero se cobra si es mucha." },
      { termino: "Factor de potencia", definicion: "Qué tan bien aprovechas la electricidad, de 0 a 1. Debajo de ~0.96 empiezas a pagar penalidad." },
      { termino: "Banco de condensadores", definicion: "Equipo que entrega la reactiva dentro de la tienda para no pedirla a la red." },
    ],
  };
}

function lecturaNocturna(ev: Evidencia): Lectura {
  const v = limpios(ev.series[0]?.valores ?? []);
  const iMax = idxMax(v);
  const ult = v.length - 1;
  const bajo = v[ult] < v[iMax];
  return {
    queMuestra:
      `Qué parte del consumo del mes ocurre con la tienda cerrada (11 pm–7 am). ` +
      `Llegó a ${num(v[iMax], 1)}% en ${nombreMes(ev.eje_x[iMax])} y está en ${num(v[ult], 1)}% en ${nombreMes(ev.eje_x[ult])}.`,
    queSignifica: bajo
      ? `Con la tienda cerrada solo deberían quedar cargas mínimas: seguridad, servidores y luces de emergencia. ` +
        `La caída de ${num(v[iMax] - v[ult], 1)} puntos demuestra que es una carga controlable: cuando alguien la ` +
        `apagó, el consumo bajó. El riesgo es que vuelva a subir si depende de una persona.`
      : `Con la tienda cerrada solo deberían quedar cargas mínimas: seguridad, servidores y luces de emergencia. ` +
        `Un consumo nocturno que no baja indica equipos que quedan prendidos sin necesidad.`,
    queHacer:
      `Programar el apagado automático (temporizadores o el sistema de control del edificio) para que no dependa ` +
      `de nadie, y revisar este porcentaje cada mes.`,
    glosario: [{ termino: "Carga base", definicion: "Lo que consume la tienda aunque esté cerrada. Mientras más baja, mejor." }],
  };
}

function lecturaContratada(ev: Evidencia): Lectura {
  const dem = ev.series.find((s) => /m[aá]xima/i.test(s.nombre)) ?? ev.series[0];
  const con = ev.series.find((s) => /contrat/i.test(s.nombre)) ?? ev.series[1];
  const d = limpios(dem?.valores ?? []);
  const c = limpios(con?.valores ?? []);
  const uso = d.map((x, i) => (c[i] ? (x / c[i]) * 100 : 0));
  const iMax = idxMax(uso);
  const margen = c[iMax] - d[iMax];
  const holgado = uso[iMax] < 80;
  return {
    queMuestra:
      `La demanda máxima de cada mes frente a la potencia contratada (${num(c[iMax])} kW). ` +
      `En ${nombreMes(ev.eje_x[iMax])} llegaste a ${num(d[iMax])} kW: el ${num(uso[iMax])}% de lo contratado.`,
    queSignifica: holgado
      ? `La potencia contratada es la capacidad que reservas con tu proveedor. Usas menos del 80%: estás ` +
        `pagando por capacidad que no aprovechas.`
      : `La potencia contratada es la capacidad que reservas con tu proveedor. Si la superas, el exceso se ` +
        `cobra con recargo. Con un margen de solo ${num(margen)} kW, un día caluroso con todo encendido ` +
        `puede hacerte pasar el límite.`,
    queHacer: holgado
      ? `Evaluar con el proveedor bajar la potencia contratada en la próxima renovación.`
      : `Bajar el pico de hora punta es más barato que ampliar el contrato. Si no se puede bajar, renegociar ` +
        `la potencia antes de que llegue la penalidad.`,
    glosario: [
      { termino: "Potencia contratada", definicion: "El máximo de kW que acordaste con tu proveedor. Es como el tamaño de la tubería que reservas." },
      { termino: "Demanda máxima", definicion: "El kW más alto que pidió la tienda en el mes, medido en bloques de 15 minutos." },
    ],
  };
}

/** Lectura del precio de la energía. La usan el hallazgo de precio y la vista del recibo. */
export function lecturaPrecio(meses: string[], precios: number[]): Lectura {
  const v = precios;
  const n = v.length - 1;
  // Mes con el mayor salto respecto al anterior.
  let iSalto = 1;
  for (let i = 1; i < v.length; i++) if (v[i] - v[i - 1] > v[iSalto] - v[iSalto - 1]) iSalto = i;
  const veces = v[0] ? v[n] / v[0] : 0;
  return {
    queMuestra:
      `Cada MWh pasó de US$ ${num(v[0], 0)} en ${nombreMes(meses[0])} a US$ ${num(v[n], 0)} en ${nombreMes(meses[n])}: ` +
      `${num(veces, 1)} veces más. El salto fuerte fue en ${nombreMes(meses[iSalto])}.`,
    queSignifica:
      `Un salto así es típico de un contrato atado al precio del mercado (el costo marginal que publica el COES). ` +
      `Entre mayo y noviembre es temporada seca: las hidroeléctricas producen menos y entran centrales a gas ` +
      `y diésel, más caras. Por eso el precio sube aunque tu consumo no cambie.`,
    queHacer:
      `Esto no se arregla apagando equipos: se negocia. Pide a tu proveedor una tarifa fija o con tope para la ` +
      `temporada seca. Mientras tanto, cada kWh ahorrado vale casi el triple en estos meses.`,
    glosario: [
      { termino: "MWh", definicion: "1 000 kWh. Es la unidad en la que se compra la energía al por mayor." },
      { termino: "Costo marginal", definicion: "El precio de la central más cara que está funcionando en cada momento. Marca el precio del mercado." },
      { termino: "Estiaje", definicion: "Temporada seca (may–nov). Hay menos agua para las hidroeléctricas y la electricidad se encarece." },
    ],
  };
}

export function lecturaHallazgo(categoria: string, ev: Evidencia): Lectura | null {
  if (ev.eje_x.length === 0 || ev.series.length === 0) return null;
  switch (categoria) {
    case "pico_19h":
      return lecturaPico(ev);
    case "reactiva":
      return lecturaReactiva(ev);
    case "tienda_cerrada":
      return lecturaNocturna(ev);
    case "potencia_contratada":
      return lecturaContratada(ev);
    case "precio_energia":
      return lecturaPrecio(ev.eje_x, limpios(ev.series[0].valores));
    default:
      return null;
  }
}

// ---------------------------------------------------------------------------
// Lecturas de las vistas de recibo y tablero
// ---------------------------------------------------------------------------

export function lecturaTotalMensual(
  meses: { mes: string; total_soles: number; energia_mwh: number }[],
): Lectura | null {
  if (meses.length < 2) return null;
  const a = meses[0];
  const b = meses[meses.length - 1];
  const varTotal = ((b.total_soles - a.total_soles) / a.total_soles) * 100;
  const varEnergia = a.energia_mwh ? ((b.energia_mwh - a.energia_mwh) / a.energia_mwh) * 100 : 0;
  const subePorPrecio = varTotal > 0 && varEnergia <= 0;
  return {
    queMuestra:
      `Tu recibo pasó de ${soles(a.total_soles)} en ${nombreMes(a.mes)} a ${soles(b.total_soles)} en ${nombreMes(b.mes)} ` +
      `(${varTotal >= 0 ? "+" : ""}${num(varTotal)}%). En el mismo periodo tu consumo ${varEnergia <= 0 ? "bajó" : "subió"} ` +
      `${num(Math.abs(varEnergia))}%.`,
    queSignifica: subePorPrecio
      ? `Pagas más usando menos energía: la subida no viene de la tienda, viene del precio. El recibo tiene tres partes: ` +
        `energía (cuánto usas × precio), potencia (tu pico en hora punta) y cargos fijos. Aquí manda el precio.`
      : `El recibo tiene tres partes: energía (cuánto usas × precio), potencia (tu pico en hora punta) y cargos fijos. ` +
        `Compara con el gráfico de precio para ver qué parte explica el cambio.`,
    queHacer: subePorPrecio
      ? `Dos frentes: negociar el precio con el proveedor y bajar el pico de hora punta, que es lo que más pesa cuando la energía está cara.`
      : `Revisa los hallazgos del Resumen: ahí están las acciones ordenadas por cuánto ahorran.`,
    glosario: [HORA_PUNTA],
  };
}

export function lecturaPerfil24h(horas: number[], kw: number[]): Lectura | null {
  if (kw.length === 0) return null;
  const iPico = idxMax(kw);
  const iBase = idxMin(kw);
  const hPico = horas[iPico];
  const enPunta = hPico >= 18 && hPico < 23;
  const total = kw.reduce((a, b) => a + b, 0);
  const energiaPunta = kw.reduce((acc, x, i) => (horas[i] >= 18 && horas[i] < 23 ? acc + x : acc), 0);
  const pctPunta = total ? (energiaPunta / total) * 100 : 0;
  const baseRel = kw[iPico] ? (kw[iBase] / kw[iPico]) * 100 : 0;
  const baseAlta = baseRel > 40;
  // Lo que se cobra como potencia es lo pedido en hora punta, no el maximo del dia:
  // un tablero cuyo maximo es a media manana pero sigue igual de cargado a las 7 pm
  // pesa en el recibo tanto como uno con el pico en hora punta.
  const kwPunta = Math.max(0, ...kw.filter((_, i) => horas[i] >= 18 && horas[i] < 23));
  const puntaRel = kw[iPico] ? (kwPunta / kw[iPico]) * 100 : 0;
  const mesetaEnPunta = !enPunta && puntaRel >= 70;
  const pesaEnPunta = enPunta || mesetaEnPunta;

  const sobrePico = enPunta
    ? `El pico cae dentro de la hora punta (6–11 pm), la franja más cara. `
    : mesetaEnPunta
      ? `Su máximo es a las ${hPico}:00, pero en hora punta (6–11 pm) sigue en ${num(kwPunta)} kW, el ` +
        `${num(puntaRel)}% de su máximo: no se alivia cuando la energía es más cara, y esa potencia es la que se cobra. `
      : `En hora punta baja a ${num(puntaRel)}% de su máximo: eso es bueno para el recibo. `;
  const sobreBase = baseAlta
    ? `En su hora más baja sigue usando el ${num(baseRel)}% de su máximo: hay equipos que nunca se apagan.`
    : `Su consumo mínimo es bajo (${num(baseRel)}% del máximo): se apaga bien cuando no se usa.`;

  return {
    queMuestra:
      `En un día laborable, el máximo es ${num(kw[iPico])} kW a las ${hPico}:00 y el mínimo ${num(kw[iBase])} kW a las ` +
      `${horas[iBase]}:00. El ${num(pctPunta)}% de la energía del día se usa en hora punta.`,
    queSignifica: sobrePico + sobreBase,
    queHacer: pesaEnPunta
      ? `Bajar la carga de este tablero entre 6 y 11 pm: adelantar trabajo antes de las 6 pm (por ejemplo, ` +
        `pre-enfriar) o apagar por turnos lo que no sea esencial.` +
        (baseAlta ? ` Y revisar qué queda encendido de madrugada.` : ``)
      : baseAlta
        ? `Revisar qué queda encendido en las horas de menor uso y programar su apagado.`
        : `Este tablero se comporta bien; mantener el horario actual.`,
    glosario: [HORA_PUNTA, { termino: "Carga base", definicion: "Lo que consume aunque no se esté usando. Mientras más baja, mejor." }],
  };
}
