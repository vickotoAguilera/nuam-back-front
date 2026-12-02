"use client";
import { useState } from "react";
import Win from "./Win";

export default function Carga({ monto, go, toast }: { monto: boolean; go: (s: string) => void; toast: (m: string) => void }) {
  const [preview, setPreview] = useState(false);
  const v = monto ? ["192770580", "64161878", "0", "111812860"] : ["0.52277400", "0.17400100", "0.00000000", "0.30322500"];
  const pre = monto ? " monto" : "";
  const filas: [string, string, string, string, string][] = [
    ["LTAM", "02-01-2025", "100000809", "LTAM ACC 1X1", "Nueva"],
    ["COPALM", "07-03-2025", "132575", "DIVIDENDO INF US$ 2,38", "Actualiza existente"],
  ];
  return (
    <Win title={`Cargar archivo carga por ${monto ? "monto" : "factor"}`}>
      <div className="bar" style={{ margin: "0 0 12px" }}>
        <button className="b" onClick={() => setPreview(true)}>Seleccionar archivo</button>
        <button className="b" onClick={() => go("fmt")}>Ver formato</button>
      </div>
      <div className="gw" style={{ maxHeight: 260 }}>
        <table>
          <thead>
            <tr>
              <th>Ejercicio</th><th>Mercado</th><th>Nemo</th><th>Fec. pago</th><th>Sec.</th><th>Descripción</th>
              {[8, 9, 10, 11].map((n) => <th key={n}>F{n}{pre}</th>)}<th>Validación</th>
            </tr>
          </thead>
          <tbody>
            {!preview && <tr><td colSpan={11} className="empty">No hay registros. Selecciona un archivo CSV para previsualizarlo.</td></tr>}
            {preview && filas.map((f) => (
              <tr key={f[2]}>
                <td>2025</td><td>AC</td><td>{f[0]}</td><td>{f[1]}</td><td>{f[2]}</td><td>{f[3]}</td>
                {v.map((x, i) => <td key={i} className="n">{x}</td>)}
                <td><span className="tag">{f[4]}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="bar">
        {monto && <button className="b p" disabled={!preview} onClick={() => toast("Factores calculados")}>Calcular factores</button>}
        <button className="b p" disabled={!preview} onClick={() => go("res")}>Grabar</button>
        <button className="b sp" onClick={() => go("mant")}>Cancelar</button>
      </div>
    </Win>
  );
}
