"use client";
import Win from "./Win";

export default function Ingreso({ go }: { go: (s: string) => void }) {
  return (
    <Win title="Ingresar calificación" style={{ maxWidth: 760 }}>
      <div className="row"><label>Mercado<input readOnly value="AC" /></label><label>Factor de actualización<input readOnly value="0" /></label></div>
      <div className="row"><label>Instrumento<input className="req" placeholder="Ej: LTAM" /></label><label>Año<input readOnly value="2025" /></label></div>
      <div className="row"><label>Descripción<input className="req" /></label><label className="ck"><input type="checkbox" /> Acogido a ISFUT</label></div>
      <div className="row"><label>Fecha pago<input className="req" type="date" /></label><label>Secuencia evento<input readOnly value="100000807" /></label></div>
      <div className="row"><label>Dividendo<input readOnly value="0" /></label><label>Valor histórico<input readOnly value="0,00000000" /></label></div>
      <div className="bar">
        <button className="b sp" onClick={() => go("mant")}>Cancelar</button>
        <button className="b p" onClick={() => go("mon")}>Ingresar</button>
      </div>
    </Win>
  );
}
