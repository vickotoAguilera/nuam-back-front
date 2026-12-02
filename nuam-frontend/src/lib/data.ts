export type Factor = { n: number; name: string };
export const FACTORES: Factor[] = [
  {
    "n": 8,
    "name": "Con crédito por IDPC generados desde 01.01.2017"
  },
  {
    "n": 9,
    "name": "Con crédito por IDPC acumulados hasta 31.12.2016"
  },
  {
    "n": 10,
    "name": "Con derecho a crédito por pago IDPC voluntario"
  },
  {
    "n": 11,
    "name": "Sin derecho a crédito"
  },
  {
    "n": 12,
    "name": "Rentas del registro RAP y diferencia inicial ex Art. 14 TER A"
  },
  {
    "n": 13,
    "name": "Otras rentas percibidas sin prioridad de imputación"
  },
  {
    "n": 14,
    "name": "Exceso de distribuciones desproporcionadas"
  },
  {
    "n": 15,
    "name": "Utilidades con ISFUT Ley 20.780"
  },
  {
    "n": 16,
    "name": "Rentas hasta 31.12.1983 y/o ISFUT Ley 21.210"
  },
  {
    "n": 17,
    "name": "Rentas exentas IGC (Art. 11 Ley 18.401), afectas a IA"
  },
  {
    "n": 18,
    "name": "Rentas exentas de IGC y/o IA"
  },
  {
    "n": 19,
    "name": "Ingresos no constitutivos de renta"
  },
  {
    "n": 20,
    "name": "No sujetos a restitución hasta 31.12.2019 (rentas afectas) · Sin derecho a devolución"
  },
  {
    "n": 21,
    "name": "No sujetos a restitución hasta 31.12.2019 (rentas afectas) · Con derecho a devolución"
  },
  {
    "n": 22,
    "name": "No sujetos a restitución desde 01.01.2020 (rentas afectas) · Sin derecho a devolución"
  },
  {
    "n": 23,
    "name": "No sujetos a restitución desde 01.01.2020 (rentas afectas) · Con derecho a devolución"
  },
  {
    "n": 24,
    "name": "Sujetos a restitución (rentas afectas) · Sin derecho a devolución"
  },
  {
    "n": 25,
    "name": "Sujetos a restitución (rentas afectas) · Con derecho a devolución"
  },
  {
    "n": 26,
    "name": "Sujetos a restitución (rentas exentas) · Sin derecho a devolución"
  },
  {
    "n": 27,
    "name": "Sujetos a restitución (rentas exentas) · Con derecho a devolución"
  },
  {
    "n": 28,
    "name": "Crédito por IPE (acum. desde 2017)"
  },
  {
    "n": 29,
    "name": "Rentas afectas, hasta 31.12.2016 · Sin derecho a devolución"
  },
  {
    "n": 30,
    "name": "Rentas afectas, hasta 31.12.2016 · Con derecho a devolución"
  },
  {
    "n": 31,
    "name": "Rentas exentas Art. 11, hasta 31.12.2016 · Sin derecho a devolución"
  },
  {
    "n": 32,
    "name": "Rentas exentas Art. 11, hasta 31.12.2016 · Con derecho a devolución"
  },
  {
    "n": 33,
    "name": "Crédito por IPE (hasta 31.12.2016)"
  },
  {
    "n": 34,
    "name": "Crédito por impuesto tasa adicional, ex Art. 21 LIR"
  },
  {
    "n": 35,
    "name": "Tasa efectiva del crédito del FUT (TEF)"
  },
  {
    "n": 36,
    "name": "Tasa efectiva del crédito del FUNT (TEX)"
  },
  {
    "n": 37,
    "name": "Devolución de capital Art. 17 N° 7 LIR"
  }
];

export type Calificacion = {
  instrumento: string;
  fechaPago: string;
  descripcion: string;
  secuencia: string;
  isfut: string;
  origen: string;
  fuente: "Manual" | "Archivo" | "Sistema";
};
export const CALIFICACIONES: Calificacion[] = [
  {
    "instrumento": "ACME",
    "fechaPago": "01-04-2025",
    "descripcion": "DIVIDENDO US$ 1,54",
    "secuencia": "133947",
    "isfut": "N",
    "origen": "CORREDOR",
    "fuente": "Manual"
  },
  {
    "instrumento": "BCOAND",
    "fechaPago": "06-03-2025",
    "descripcion": "DIVIDENDO US$ 0,304188",
    "secuencia": "135010",
    "isfut": "N",
    "origen": "CORREDOR",
    "fuente": "Archivo"
  },
  {
    "instrumento": "BCOAND",
    "fechaPago": "04-04-2025",
    "descripcion": "DIVIDENDO US$ 0,325202",
    "secuencia": "135905",
    "isfut": "N",
    "origen": "CORREDOR",
    "fuente": "Archivo"
  },
  {
    "instrumento": "CMPAND",
    "fechaPago": "31-03-2025",
    "descripcion": "DIVIDENDO US$ 0,4",
    "secuencia": "134636",
    "isfut": "N",
    "origen": "SISTEMA",
    "fuente": "Sistema"
  },
  {
    "instrumento": "COPALM",
    "fechaPago": "07-03-2025",
    "descripcion": "DIVIDENDO INF US$ 2,38",
    "secuencia": "132575",
    "isfut": "S",
    "origen": "CORREDOR",
    "fuente": "Manual"
  },
  {
    "instrumento": "ENELSUR",
    "fechaPago": "09-05-2025",
    "descripcion": "DIVIDENDO US$ 0,82",
    "secuencia": "136086",
    "isfut": "N",
    "origen": "SISTEMA",
    "fuente": "Sistema"
  },
  {
    "instrumento": "FALAND",
    "fechaPago": "28-03-2025",
    "descripcion": "DIVIDENDO US$ 0,26",
    "secuencia": "134312",
    "isfut": "N",
    "origen": "CORREDOR",
    "fuente": "Archivo"
  },
  {
    "instrumento": "LTAM",
    "fechaPago": "02-01-2025",
    "descripcion": "LTAM ACC 1X1",
    "secuencia": "100000809",
    "isfut": "N",
    "origen": "CORREDOR",
    "fuente": "Manual"
  }
];

/** Los factores 8 a 19 (índices 0 a 11) son la base del cálculo y su suma no puede superar 1 (RF-05). */
export const BASE_COUNT = 12;
export const toNum = (s: string) => parseFloat(String(s).replace(",", ".")) || 0;
export const fmt8 = (n: number) => n.toFixed(8);
export const pad = (n: number) => String(n).padStart(2, "0");

/** Validación de entrada: solo números. Factor = 1 entero y hasta 8 decimales (RNF-06). Monto = hasta 4 decimales. */
export const RE_FACTOR = /^\d?([.,]\d{0,8})?$/;
export const RE_MONTO = /^\d*([.,]\d{0,4})?$/;
