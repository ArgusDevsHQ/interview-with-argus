import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Retirement What-If Explorer",
  description: "Interactive retirement plan sensitivity explorer",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
