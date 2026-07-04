import type { Metadata, Viewport } from "next";
import { inter, jetbrainsMono, schibsted, sourceSerif } from "./fonts";
import "./globals.css";

export const metadata: Metadata = {
  title: "Grue — votre déclaration préalable, prête pour la mairie",
  description:
    "Tapez votre adresse. Voyez votre parcelle et la règle qui s'applique — en 10 secondes. " +
    "Dossier de déclaration préalable assemblé, relu par un instructeur simulé avant le vrai.",
};

export const viewport: Viewport = {
  themeColor: "#F5F6F4",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="fr"
      className={`${schibsted.variable} ${inter.variable} ${jetbrainsMono.variable} ${sourceSerif.variable} h-full`}
    >
      <body className="min-h-full flex flex-col">{children}</body>
    </html>
  );
}
