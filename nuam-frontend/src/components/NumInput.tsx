"use client";
import { RE_FACTOR, RE_MONTO } from "@/lib/data";

type Props = {
  value: string;
  onChange: (v: string) => void;
  kind: "factor" | "monto";
  invalid?: boolean;
  placeholder?: string;
};

/** Campo numérico: rechaza letras y símbolos mientras se escribe. */
export default function NumInput({ value, onChange, kind, invalid, placeholder }: Props) {
  const re = kind === "factor" ? RE_FACTOR : RE_MONTO;
  return (
    <input
      inputMode="decimal"
      value={value}
      placeholder={placeholder}
      onFocus={(e) => e.target.select()}
      onMouseUp={(e) => e.preventDefault()}
      style={invalid ? { borderColor: "var(--err)" } : undefined}
      onChange={(e) => {
        const v = e.target.value;
        if (v === "" || re.test(v)) onChange(v);
      }}
    />
  );
}
