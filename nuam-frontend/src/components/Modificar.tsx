"use client";
import { useState } from "react";
import { FACTORES } from "@/lib/data";
import FactorGrid from "./FactorGrid";
import Win from "./Win";

export default function Modificar({ go, toast }: { go: (s: string) => void; toast: (m: string) => void }) {
  const [vals, setVals] = useState<string[]>(FACTORES.map((_, i) => (i === 8 ? "1,00000000" : "0,00000000")));
  const ro: [string, string][][] = [
    [["Mercado", "AC"], ["Instrumento", "FROWARD"], ["Valor histórico", "0,00000000"]],
    [["Fecha pago", "23-05-2023"], ["Evento capital", "0"], ["Descripción", "DIVIDENDO DE PRUEBA"]],
    [["Secuencia evento", "100000391"], ["Año", "2023"], ["Última modificación", "30-10-2026 10:42"]],
  ];
  return (
    <Win title="Modificar calificación tributaria">
      {ro.map((fila, k) => (
        <div className="row" key={k}>
          {fila.map(([l, v]) => <label key={l}>{l}<input readOnly value={v} /></label>)}
        </div>
      ))}
      <FactorGrid kind="factor" values={vals} onChange={(i, v) => { const c = [...vals]; c[i] = v; setVals(c); }} />
      <div className="bar">
        <button className="b p sp" onClick={() => { toast("Calificación guardada"); go("mant"); }}>Guardar</button>
      </div>
    </Win>
  );
}
