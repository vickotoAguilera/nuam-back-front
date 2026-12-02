"use client";
import { BASE_COUNT, fmt8, toNum } from "@/lib/data";
import FactorGrid from "./FactorGrid";
import Win, { CalifHead } from "./Win";

type Props = {
  factores: string[];
  setFactores: (f: string[]) => void;
  go: (s: string) => void;
  toast: (m: string) => void;
};

export default function Factores({ factores, setFactores, go, toast }: Props) {
  const suma = factores.slice(0, BASE_COUNT).reduce((a, v) => a + toNum(v), 0);
  const ok = suma <= 1.00000001;
  return (
    <Win title="Ingreso de factores" extra="Ingreso por montos ☐">
      <CalifHead />
      <FactorGrid
        kind="factor"
        values={factores}
        invalidUpTo={ok ? 0 : BASE_COUNT}
        onChange={(i, v) => { const c = [...factores]; c[i] = v; setFactores(c); }}
      />
      <div className={`sum ${ok ? "good" : "bad"}`}>
        Suma F8–F19: {fmt8(suma)} {ok ? "(válida)" : "– supera 1. Corrige los factores 8 a 19 para poder grabar"}
      </div>
      <div className="bar">
        <button className="b p sp" disabled={!ok} onClick={() => { toast("Calificación guardada"); go("mant"); }}>Grabar</button>
        <button className="b" onClick={() => go("mant")}>Cancelar</button>
      </div>
    </Win>
  );
}
