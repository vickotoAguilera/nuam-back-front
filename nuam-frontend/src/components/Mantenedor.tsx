"use client";
import { useState } from "react";
import { CALIFICACIONES, FACTORES, type Calificacion } from "@/lib/data";
import Win from "./Win";

type Props = { go: (s: string) => void; toast: (m: string) => void };

export default function Mantenedor({ go, toast }: Props) {
  const [datos, setDatos] = useState<Calificacion[]>(CALIFICACIONES);
  const [origen, setOrigen] = useState("TODOS");
  const [fuente, setFuente] = useState("Todas");
  const [buscado, setBuscado] = useState(true);
  const [sel, setSel] = useState<Calificacion | null>(null);
  const [confirmar, setConfirmar] = useState(false);

  const filas = buscado ? datos.filter((r) => (origen === "TODOS" || r.origen === origen) && (fuente === "Todas" || r.fuente === fuente)) : [];

  const limpiar = () => { setOrigen("TODOS"); setFuente("Todas"); setBuscado(false); setSel(null); };
  const buscar = () => { setBuscado(true); setSel(null); };
  const eliminar = () => {
    if (!sel) return;
    setDatos((d) => d.filter((x) => x !== sel));
    setSel(null); setConfirmar(false); toast("Calificación eliminada");
  };

  return (
    <>
      <Win title="Calificaciones tributarias">
        <div className="row">
          <label>Mercado<select><option>ACCIONES</option><option>CFI</option><option>FONDOS MUTUOS</option></select></label>
          <label>Origen<select value={origen} onChange={(e) => setOrigen(e.target.value)}><option>TODOS</option><option>CORREDOR</option><option>SISTEMA</option></select></label>
          <label>Fuente de ingreso<select value={fuente} onChange={(e) => setFuente(e.target.value)}><option>Todas</option><option>Manual</option><option>Archivo</option><option>Sistema</option></select></label>
          <label>Periodo comercial<select><option>2025</option><option>2024</option><option>2023</option></select></label>
          <label className="ck"><input type="checkbox" /> Calificación pendiente</label>
          <button className="b p" onClick={buscar}>Buscar</button>
          <button className="b" onClick={limpiar}>Limpiar</button>
        </div>
        <div className="gw">
          <table>
            <thead>
              <tr>
                <th>Ejercicio</th><th>Instrumento</th><th>Fecha pago</th><th>Descripción</th><th>Sec. evento</th><th>Factor actualiz.</th>
                {FACTORES.slice(0, 6).map((f) => <th key={f.n}>Factor-{f.n}</th>)}
                <th>…</th><th>Acogido ISFUT</th><th>Origen</th><th>Fuente de ingreso</th>
              </tr>
            </thead>
            <tbody>
              {filas.length === 0 && <tr><td colSpan={16} className="empty">No hay registros.</td></tr>}
              {filas.map((r) => (
                <tr key={r.secuencia + r.instrumento} className={sel === r ? "sel" : ""} onClick={() => setSel(r)}>
                  <td className="n">2025</td><td>{r.instrumento}</td><td>{r.fechaPago}</td><td>{r.descripcion}</td><td>{r.secuencia}</td><td className="n">0</td>
                  {FACTORES.slice(0, 6).map((f) => <td key={f.n} className="n">0.00000000</td>)}
                  <td>…</td><td>{r.isfut}</td><td>{r.origen}</td><td><span className="tag">{r.fuente}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="pg"><span>Página 1</span><span>{filas.length ? `Elementos mostrados 1 - ${filas.length} de ${filas.length}` : "No hay registros"}</span></div>
        <div className="bar">
          <button className="b p" onClick={() => go("ing")}>Ingresar</button>
          <button className="b" disabled={!sel} onClick={() => go("mod")}>Modificar</button>
          <button className="b" disabled={!sel} onClick={() => setConfirmar(true)}>Eliminar</button>
          <button className="b" disabled>Copiar</button>
          <button className="b" onClick={() => go("cf")}>Carga por factor</button>
          <button className="b" onClick={() => go("cm")}>Carga por monto</button>
          <button className="b sp">Opciones</button>
        </div>
      </Win>
      {confirmar && sel && (
        <div className="mo">
          <Win title="Eliminar calificación" className="dlg">
            <p>Vas a eliminar la calificación de <b>{sel.instrumento}</b> con fecha de pago <b>{sel.fechaPago}</b> (secuencia {sel.secuencia}, fuente {sel.fuente}).</p>
            <p style={{ color: "var(--mut)" }}>Esta acción no se puede deshacer y queda registrada en el log.</p>
            <div className="bar">
              <button className="b sp" onClick={() => setConfirmar(false)}>Cancelar</button>
              <button className="b p" onClick={eliminar}>Eliminar calificación</button>
            </div>
          </Win>
        </div>
      )}
    </>
  );
}
