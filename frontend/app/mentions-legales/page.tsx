import Link from "next/link";
import { CraneWordmark } from "@/components/CraneMark";

export const metadata = { title: "Grue — mentions légales" };

export default function MentionsLegales() {
  return (
    <main className="mx-auto w-full max-w-[720px] px-6 py-16">
      <Link href="/" aria-label="Grue — accueil">
        <CraneWordmark />
      </Link>
      <h1 className="type-display mt-10 text-[32px]">Mentions légales</h1>
      <div className="mt-6 space-y-4 text-[15.5px] leading-relaxed text-plume">
        <p>
          Grue est un prototype de démonstration. Le dossier produit ne vaut pas dépôt et ne
          remplace pas l&apos;instruction de votre mairie.
        </p>
        <p>
          Données cadastrales et de zonage : Base Adresse Nationale, IGN (API Carto,
          Géoplateforme), Géoportail de l&apos;urbanisme. La relecture «&nbsp;instructeur
          simulé&nbsp;» est produite par une intelligence artificielle et signalée comme telle.
        </p>
        <p>
          Éditeur, hébergeur et contact&nbsp;: à compléter avant mise en ligne publique.
        </p>
      </div>
    </main>
  );
}
