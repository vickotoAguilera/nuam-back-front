"use client";
import Win from "./Win";

const R: [number, string, string, string, "g" | "e", string, string][] = [
  [2, "LTAM", "02-01-2025", "100000809", "g", "Nueva", "Agregada al mantenedor."],
  [3, "COPALM", "07-03-2025", "132575", "g", "Actualizada", "Se reemplazaron los factores F8 a F19."],
  [4, "FALAND", "28-03-2025", "134312", "e", "Error", "Suma de F8–F19 = 1,02300000. Debe ser menor o igual a 1."],
  [5, "ENELSUR", "09-05-2025", "136086", "e", "Error", "Fecha de pago inválida. Formato esperado: DD-MM-AAAA."],
];

export default function Resultado({ go, toast }: { go: (s: string) => void; toast: (m: string) => void }) {
  return (
    <Win title="Resultado de la carga" extra="archivo_factores_2025.csv">
      <div className="kps">
        <div className="kp">Filas leídas<b>4</b></div>
        <div className="kp g">Nuevas<b>1</b></div>
        <div className="kp g">Actualizadas<b>1</b></div>
        <div className="kp e">Con error<b>2</b></div>
      </div>
      <div className="sum">Se grabaron 2 de 4 filas. Las 2 filas con error no se cargaron. Carga registrada en el log el 30-10-2026 10:42.</div>
      <div className="gw" style={{ maxHeight: 300 }}>
        <table>
          <thead><tr><th>Fila</th><th>Instrumento</th><th>Fecha pago</th><th>Sec. evento</th><th>Resultado</th><th>Detalle</th></tr></thead>
          <tbody>
            {R.map((r) => (
              <tr key={r[0]}><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]}</td><td><span className={`tag ${r[4]}`}>{r[5]}</span></td><td>{r[6]}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="bar">
        <button className="b" onClick={() => toast("Descargando errores.csv")}>Descargar filas con error</button>
        <button className="b p sp" onClick={() => go("mant")}>Volver al mantenedor</button>
      </div>
    </Win>
  );
}
