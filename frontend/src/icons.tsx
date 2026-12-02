import { useId, type SVGProps } from "react";

type IconProps = SVGProps<SVGSVGElement>;

function base(children: React.ReactNode, props: IconProps) {
  return (
    <svg
      width={20}
      height={20}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.8}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
      {...props}
    >
      {children}
    </svg>
  );
}

export const IconResumen = (p: IconProps) =>
  base(
    <>
      <path d="M3 13.5 12 4l9 9.5" />
      <path d="M5.5 11.5V20h13v-8.5" />
      <path d="M10 20v-5h4v5" />
    </>,
    p,
  );

export const IconTienda = (p: IconProps) =>
  base(
    <>
      <circle cx="12" cy="4.2" r="1.6" />
      <path d="M12 5.8v3" />
      <path d="M6 10.5h12" />
      <path d="M12 8.8 6 10.5v3.2l6 1.6 6-1.6v-3.2z" />
      <circle cx="7" cy="18.5" r="1.4" />
      <circle cx="12" cy="18.5" r="1.4" />
      <circle cx="17" cy="18.5" r="1.4" />
      <path d="M9 14.4v2.3M12 15.3v1.4M15 14.4v2.3" />
    </>,
    p,
  );

export const IconRecibo = (p: IconProps) =>
  base(
    <>
      <path d="M6 3h12v18l-2.5-1.6L13 21l-1-1.6L11 21l-2.5-1.6L6 21z" />
      <path d="M9 8h6M9 11.5h6M9 15h4" />
    </>,
    p,
  );

export const IconChat = (p: IconProps) =>
  base(
    <>
      <path d="M4 5.5h16v10.5H9.5L5.5 19v-3H4z" />
      <path d="M8 9.5h8M8 12.5h5" />
    </>,
    p,
  );

export const IconHoja = (p: IconProps) =>
  base(<path d="M5 19c8 0 13.5-5.5 13.5-13.5C10.5 5.5 5 11 5 19Zm0 0c0-4 2-7 5.5-9" />, p);

/** KAREN (trazo, para usar dentro de texto): la K cuyos brazos forman un rayo. */
export const IconKaren = (p: IconProps) =>
  base(
    <>
      <path d="M6.5 4.5v15" />
      <path d="M17.5 4.5 12.6 10.6h3.6l2.8 8.9-7.6-7.4H8.4" />
    </>,
    p,
  );

/** Logo de KAREN: K + rayo sobre un cuadro con degradado. El mismo dibujo está en public/favicon.svg. */
export function LogoKaren({ size = 36, title }: { size?: number; title?: string }) {
  const id = "karen-g" + useId().replace(/[^a-zA-Z0-9_-]/g, ""); // los ":" de useId rompen url(#...)
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" role={title ? "img" : undefined} aria-hidden={title ? undefined : true}>
      {title && <title>{title}</title>}
      <defs>
        <linearGradient id={id} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#6ff2c6" />
          <stop offset="0.55" stopColor="#1fb487" />
          <stop offset="1" stopColor="#0b6b53" />
        </linearGradient>
      </defs>
      <rect width="40" height="40" rx="12" fill={`url(#${id})`} />
      <rect x="10" y="9" width="4.6" height="22" rx="2.1" fill="#fff" />
      <path d="M23.2 8h7.3l-7 9.4h5.6L32 33 20.4 21.4h-4.2z" fill="#fff" stroke="#fff" strokeWidth="0.6" strokeLinejoin="round" />
    </svg>
  );
}

export const IconFlecha = (p: IconProps) => base(<path d="M5 12h14M13 6l6 6-6 6" />, p);

export const IconEnviar =(p: IconProps) => base(<path d="M4 20 20 12 4 4l2 7 10 1-10 1z" />, p);

export const IconBasura = (p: IconProps) =>
  base(
    <>
      <path d="M4.5 7h15M9.5 7V4.5h5V7" />
      <path d="M6.5 7l1 12.5h9l1-12.5" />
      <path d="M10.2 10.5v6M13.8 10.5v6" />
    </>,
    p,
  );

export const IconCerrar =(p: IconProps) => base(<path d="M6 6l12 12M18 6 6 18" />, p);

/** Iconos por categoria de hallazgo (contracts/openapi.yaml#Hallazgo.categoria). */
const porCategoria: Record<string, (p: IconProps) => React.ReactElement> = {
  pico_19h: (p) => base(<><circle cx="12" cy="12" r="8.5" /><path d="M12 7.5V12l3 2" /></>, p),
  reactiva: (p) => base(<path d="M13 3 5 13.5h5.5L10.5 21 19 10h-5.5z" />, p),
  tienda_cerrada: (p) => base(<path d="M20 14.2A8.5 8.5 0 1 1 10.3 4a7 7 0 0 0 9.7 10.2Z" />, p),
  potencia_contratada: (p) =>
    base(
      <>
        <path d="M4 18a8 8 0 0 1 16 0" />
        <path d="M12 18l4-6" />
        <path d="M4 18h16" />
      </>,
      p,
    ),
  precio_energia: (p) => base(<><path d="M4 16l5-6 4 3 6-7" /><path d="M14 6h5v5" /></>, p),
  clima: (p) =>
    base(
      <>
        <path d="M12 2.5v19M4.5 7l15 10M19.5 7l-15 10" />
      </>,
      p,
    ),
  transformador: (p) => base(<><rect x="5" y="7" width="14" height="11" rx="1.5" /><path d="M9 4.5v2.5M15 4.5v2.5M12 11v3M9.5 12.5h5" /></>, p),
  no_medido: (p) => base(<><circle cx="12" cy="12" r="8.5" /><path d="M12 15.2v.1M10.3 9.6a1.9 1.9 0 1 1 2.8 1.7c-.8.5-1.1.9-1.1 1.7" /></>, p),
};

export function IconCategoria({ categoria, ...rest }: { categoria?: string } & IconProps) {
  const Comp = (categoria && porCategoria[categoria]) || porCategoria.no_medido;
  return Comp(rest);
}
