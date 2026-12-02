import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "nuam – Calificaciones Tributarias",
  description: "Mantenedor de calificaciones tributarias",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <head>
        <link
          href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700&family=PT+Serif:wght@400;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>{children}</body>
    </html>
  );
}
