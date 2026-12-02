import { FACTORES } from "@/lib/data";
import Win from "./Win";

export default function Formato() {
  const base: [string, string, number, number, string][] = [
    ["EJERCICIO", "NUMBER", 4, 0, "2025"], ["MERCADO", "STRING", 2, 0, "AC"], ["NEMO", "STRING", 40, 0, "LTAM"],
    ["FEC_PAGO", "STRING", 10, 0, "30-12-2025"], ["SEC_EVE", "NUMBER", 10, 0, "0123456789"], ["DESCRIPCION", "STRING", 50, 0, "DIVIDENDO US$ 0,4"],
  ];
  const rows = [...base, ...FACTORES.map((f): [string, string, number, number, string] => [`F${f.n} – ${f.name}`, "NUMBER", 16, 4, "123456789.1234"])];
  return (
    <Win title="Formato archivo de carga" style={{ maxWidth: 820 }}>
      <div className="gw" style={{ maxHeight: 480 }}>
        <table>
          <thead><tr><th>Pos.</th><th>Campo</th><th>Tipo</th><th>Largo</th><th>Decim.</th><th>Oblig.</th><th>Ejemplo</th></tr></thead>
          <tbody>
            {rows.map((r, i) => <tr key={i}><td>{i}</td><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]}</td><td>S</td><td>{r[4]}</td></tr>)}
          </tbody>
        </table>
      </div>
    </Win>
  );
}
