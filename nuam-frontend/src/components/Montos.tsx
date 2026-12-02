"use client";
import { useState } from "react";
import { BASE_COUNT, FACTORES, fmt8, toNum } from "@/lib/data";
import FactorGrid from "./FactorGrid";
import Win, { CalifHead } from "./Win";

type Props = {
  montos: string[];
  setMontos: (m: string[]) => void;
  setFactores: (f: string[]) => void;
  go: (s: string) => void;
};

export default function Montos({ montos, setMontos, setFactores, go }: Props) {
  const [msg, setMsg] = useState<{ tipo: "" | "good" | "bad"; texto: string }>({ tipo: "", texto: "Ingresa montos y presiona Calcular." });
  const [calculado, setCalculado] = useState(false);

  const calcular = () => {
    const total = montos.slice(0, BASE_COUNT).reduce((a, m) => a + toNum(m), 0);
    if (total <= 0) {
      setMsg({ tipo: "bad", texto: "Ingresa al menos un monto entre los factores 8 y 19." });
      setCalculado(false);
      return;
    }
    // Regla de la hoja de homologación: monto de la columna / suma de los montos 8 a 19
    setFactores(FACTORES.map((_, i) => fmt8(toNum(montos[i]) / total)));
    setMsg({ tipo: "good", texto: `Total base (F8–F19): $${total.toLocaleString("es-CL")}. Factores calculados.` });
    setCalculado(true);
  };

  return (
    <Win title="Ingreso de montos" extra="Ingreso por montos ✔">
      <CalifHead />
      <FactorGrid
        kind="monto"
        values={montos}
        placeholder="0"
        onChange={(i, v) => { const c = [...montos]; c[i] = v; setMontos(c); setCalculado(false); }}
      />
      <div className={`sum ${msg.tipo}`}>{msg.texto}</div>
      <div className="bar">
        <button className="b p sp" onClick={calcular}>Calcular</button>
        <button className="b" disabled={!calculado} onClick={() => go("fac")}>Continuar a factores</button>
        <button className="b" onClick={() => go("mant")}>Cancelar</button>
      </div>
    </Win>
  );
}
