"use client";
import { FACTORES, pad } from "@/lib/data";
import NumInput from "./NumInput";

type Props = {
  values: string[];
  onChange: (i: number, v: string) => void;
  kind: "factor" | "monto";
  invalidUpTo?: number; // marca en rojo los primeros N campos
  placeholder?: string;
};

export default function FactorGrid({ values, onChange, kind, invalidUpTo = 0, placeholder }: Props) {
  return (
    <div className="grid">
      {FACTORES.map((f, i) => (
        <label key={f.n}>
          Factor-{pad(f.n)}
          <small>{f.name}</small>
          <NumInput
            kind={kind}
            value={values[i]}
            placeholder={placeholder}
            invalid={i < invalidUpTo}
            onChange={(v) => onChange(i, v)}
          />
        </label>
      ))}
    </div>
  );
}
