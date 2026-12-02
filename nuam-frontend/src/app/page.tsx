"use client";
import { useRef, useState } from "react";
import { FACTORES } from "@/lib/data";
import Mantenedor from "@/components/Mantenedor";
import Ingreso from "@/components/Ingreso";
import Montos from "@/components/Montos";
import Factores from "@/components/Factores";
import Modificar from "@/components/Modificar";
import Carga from "@/components/Carga";
import Resultado from "@/components/Resultado";
import Formato from "@/components/Formato";

const PANTALLAS: [string, string, string][] = [
  ["mant", "Mantenedor", "Historia 1 · Filtros por mercado, origen y periodo; grilla con ISFUT, origen y factores 8–37. Selecciona una fila para habilitar Modificar y Eliminar."],
  ["ing", "Ingresar calificación", "Historia 2 · Datos mínimos. Campos resaltados son obligatorios; la secuencia de evento parte sobre 10.000."],
  ["mon", "Ingreso por montos", "Historia 3 · Ingresa montos en pesos y presiona Calcular. Los factores 8 a 19 no pueden sumar más de 1."],
  ["fac", "Ingreso por factores", "Historia 4 · Factores calculados y editables. Si F8–F19 suman más de 1 el botón Grabar se bloquea."],
  ["mod", "Modificar", "Historia 5 · Instrumento, fecha y secuencia solo lectura. Se registra la fecha de la última modificación."],
  ["cf", "Carga por factor", "Historias 8 y 10 · Previsualiza el CSV, valida formato y actualiza o agrega según la llave."],
  ["cm", "Carga por monto", "Historias 9 y 10 · Igual que por factor, pero el sistema calcula los factores antes de grabar."],
  ["res", "Resultado de carga", "Historia 10 · Resumen tras grabar un archivo: qué se agregó, qué se actualizó y qué filas no se cargaron y por qué."],
  ["fmt", "Formato de archivo", "Formato del CSV de carga (botón Ver formato). Posiciones 0–5 fijas y luego F8 a F37 con 4 decimales."],
];

export default function Home() {
  const [pantalla, setPantalla] = useState("mant");
  const [montos, setMontos] = useState<string[]>(FACTORES.map(() => ""));
  const [factores, setFactores] = useState<string[]>(FACTORES.map(() => "0.00000000"));
  const [msg, setMsg] = useState("");
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const go = (s: string) => { setPantalla(s); window.scrollTo(0, 0); };
  const toast = (m: string) => {
    setMsg(m);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setMsg(""), 2200);
  };
  const nota = PANTALLAS.find((p) => p[0] === pantalla)?.[2];

  return (
    <>
      <header>
        <div className="logo">n</div>
        <div><b>nuam</b><br /><span>Plataforma de inversiones · Mockup HDU Calificaciones Tributarias</span></div>
      </header>
      <nav>
        {PANTALLAS.map(([k, n]) => (
          <button key={k} className={pantalla === k ? "on" : ""} onClick={() => go(k)}>{n}</button>
        ))}
      </nav>
      <main>
        <p className="note">{nota}</p>
        {pantalla === "mant" && <Mantenedor go={go} toast={toast} />}
        {pantalla === "ing" && <Ingreso go={go} />}
        {pantalla === "mon" && <Montos montos={montos} setMontos={setMontos} setFactores={setFactores} go={go} />}
        {pantalla === "fac" && <Factores factores={factores} setFactores={setFactores} go={go} toast={toast} />}
        {pantalla === "mod" && <Modificar go={go} toast={toast} />}
        {pantalla === "cf" && <Carga monto={false} go={go} toast={toast} />}
        {pantalla === "cm" && <Carga monto go={go} toast={toast} />}
        {pantalla === "res" && <Resultado go={go} toast={toast} />}
        {pantalla === "fmt" && <Formato />}
      </main>
      <div className={`toast ${msg ? "show" : ""}`}>{msg}</div>
    </>
  );
}
