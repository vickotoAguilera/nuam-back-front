import type { ReactNode } from "react";

export default function Win({ title, extra, children, className, style }: { title: string; extra?: string; children: ReactNode; className?: string; style?: React.CSSProperties }) {
  return (
    <div className={`win ${className ?? ""}`} style={style}>
      <div className="wh">
        <h2>{title}</h2>
        <span>{extra}</span>
      </div>
      <div className="wb">{children}</div>
    </div>
  );
}

export function CalifHead() {
  const items: [string, string][] = [["Mercado", "AC"], ["Instrumento", "LTAM"], ["Fecha pago", "02-01-2025"], ["Secuencia evento", "100000809"], ["Año", "2025"], ["Descripción", "LTAM ACC 1X1"]];
  return (
    <div className="row">
      {items.map(([l, v]) => (
        <label key={l}>
          {l}
          <input readOnly value={v} />
        </label>
      ))}
    </div>
  );
}
