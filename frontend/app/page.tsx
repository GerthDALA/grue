import Link from "next/link";
import { CraneMark, CraneWordmark } from "@/components/CraneMark";
import { LetterSheet } from "@/components/LetterSheet";
import { WaitlistForm } from "@/components/WaitlistForm";
import { HeroResolver } from "@/components/landing/HeroResolver";
import verdictFixture from "@/lib/fixtures/instructeur_verdict.json";

/* Landing — one job: waitlist signups. Every element builds belief or asks
   for the email. Red budget per viewport: nav CTA + one action, never more. */

export default function Landing() {
  return (
    <div className="flex min-h-screen flex-col">
      <Nav />
      <main className="flex-1">
        <Hero />
        <PainLines />
        <HowItWorks />
        <InstructeurSection />
        <PricingAnchor />
        <WaitlistSection />
      </main>
      <Footer />
    </div>
  );
}

function Nav() {
  return (
    <header className="sticky top-0 z-40 border-b border-plume-18 bg-brume/90 backdrop-blur">
      <div className="mx-auto flex h-16 w-full max-w-[1120px] items-center justify-between px-6">
        <Link href="/" aria-label="Grue — accueil">
          <CraneWordmark />
        </Link>
        <nav className="flex items-center gap-5">
          <Link
            href="/app"
            className="hidden px-2 py-2.5 text-[15px] font-[500] text-encre underline-offset-4 transition-colors duration-150 hover:underline sm:block"
          >
            Essayer la démo
          </Link>
          <a
            href="#waitlist"
            className="inline-flex items-center rounded-lg bg-couronne px-4 py-2.5 text-[14px] font-[550] leading-none text-aile transition-colors duration-150 hover:bg-[#a92724]"
          >
            Rejoindre la liste d&apos;attente
          </a>
        </nav>
      </div>
    </header>
  );
}

function Hero() {
  return (
    <section className="relative overflow-hidden">
      {/* the one large, quiet crane — ghosted into the right margin */}
      <CraneMark
        size={520}
        className="pointer-events-none absolute -right-16 top-16 hidden text-encre opacity-[0.06] lg:block"
        title=""
      />
      <div className="relative mx-auto w-full max-w-[1120px] px-6 pb-20 pt-16 sm:pt-24">
        <div className="max-w-[700px]">
          <h1 className="type-display text-balance text-[40px] sm:text-[54px]">
            Votre déclaration préalable, prête à déposer en mairie.
          </h1>
          <p className="mt-5 max-w-[540px] text-[18px] leading-relaxed text-plume">
            Tapez votre adresse. Voyez votre parcelle et la règle qui s&apos;applique — en
            10&nbsp;secondes.
          </p>
          <div className="mt-8">
            <HeroResolver />
          </div>
        </div>
      </div>
    </section>
  );
}

const PAINS = [
  "Dossier refusé pour un plan de masse pas à l'échelle. Trois semaines perdues.",
  "Deux soirées sur service-public.fr, toujours pas la liste des pièces pour mon abri.",
  "Le dessinateur m'a demandé 600 € pour deux plans et un formulaire CERFA.",
];

function PainLines() {
  return (
    <section className="border-y border-plume-18 bg-aile">
      <div className="mx-auto grid w-full max-w-[1120px] gap-8 px-6 py-14 sm:grid-cols-3">
        {PAINS.map((p) => (
          <blockquote key={p} className="border-l-2 border-plume-40 pl-4">
            <p className="text-[15.5px] leading-relaxed text-encre">«&nbsp;{p}&nbsp;»</p>
          </blockquote>
        ))}
      </div>
    </section>
  );
}

/* Three steps — a true sequence, so the numbering is honest. Each visual is
   a faithful miniature of the real screen, not an icon. */

function HowItWorks() {
  return (
    <section className="mx-auto w-full max-w-[1120px] px-6 py-20">
      <h2 className="type-display text-[28px] sm:text-[34px]">
        De votre adresse au dossier déposé
      </h2>
      <div className="mt-10 grid gap-6 lg:grid-cols-3">
        <Step
          n={1}
          title="Tapez votre adresse"
          body="Votre parcelle cadastrale, sa zone au PLU, et le régime qui s'applique à votre projet."
        >
          <div className="rounded-lg border border-plume-18 bg-brume px-3 py-2.5">
            <p className="text-[13px] text-plume">10 rue de Kérampont, Lannion</p>
          </div>
          <p className="type-data mt-3 text-[12px] leading-relaxed text-encre">
            AB-0123 · 645 m² · zone UC
            <br />
            <span className="text-plume">abri 12 m² → déclaration préalable</span>
          </p>
        </Step>
        <Step
          n={2}
          title="Répondez au greffier"
          body="Une question à la fois : emprise, matériaux, couleurs. Chaque réponse devient une pièce du dossier."
        >
          <div className="space-y-2">
            <p className="rounded-lg bg-brume px-3 py-2 text-[13px] leading-snug text-encre">
              Quelle sera son emprise au sol en m²&nbsp;?
            </p>
            <p className="ml-8 rounded-lg border border-plume-18 px-3 py-2 text-[13px] text-encre">
              12 m² au sol.
            </p>
            <p className="type-data text-[12px] text-plume">
              → Emprise au sol&nbsp;: <span className="text-encre">12 m²</span>
            </p>
          </div>
        </Step>
        <Step
          n={3}
          title="Déposez le dossier"
          body="CERFA rempli, plans DP1 et DP2, notice, photos classées — un PDF prêt pour la mairie."
        >
          <ul className="space-y-1.5">
            {[
              ["DP1", "Plan de situation"],
              ["DP2", "Plan de masse"],
              ["CERFA", "13703 complété"],
              ["DP8", "Photo environnement"],
            ].map(([code, label]) => (
              <li key={code} className="flex items-center gap-2 text-[13px]">
                <span className="text-roseau">✓</span>
                <span className="type-data text-[12px]">{code}</span>
                <span className="text-plume">{label}</span>
              </li>
            ))}
          </ul>
        </Step>
      </div>
    </section>
  );
}

function Step({
  n,
  title,
  body,
  children,
}: {
  n: number;
  title: string;
  body: string;
  children: React.ReactNode;
}) {
  return (
    <div className="flex flex-col rounded-xl border border-plume-18 bg-aile p-6 shadow-card">
      <p className="type-data text-[13px] text-plume">{n}</p>
      <h3 className="type-title mt-1 text-[20px]">{title}</h3>
      <p className="mt-2 text-[14.5px] leading-relaxed text-plume">{body}</p>
      <div className="mt-5 border-t border-plume-18 pt-5">{children}</div>
    </div>
  );
}

function InstructeurSection() {
  return (
    <section className="border-y border-plume-18 bg-plume-08">
      <div className="mx-auto w-full max-w-[1120px] px-6 py-20">
        <div className="mx-auto max-w-[640px]">
          <LetterSheet letterFr={verdictFixture.letter_fr} />
          <p className="mt-5 text-center text-[15px] text-plume">
            Un instructeur simulé relit votre dossier avant le vrai. Il note ce qui manque,
            pièce par pièce — vous corrigez avant de déposer.
          </p>
        </div>
      </div>
    </section>
  );
}

function PricingAnchor() {
  return (
    <section className="mx-auto w-full max-w-[1120px] px-6 py-20">
      <div className="mx-auto max-w-[760px] space-y-3 text-center">
        <p className="type-display text-balance text-[22px] text-plume sm:text-[26px]">
          89&nbsp;€ pour dessiner vous-même. 549&nbsp;€ pour qu&apos;on le fasse sans vous.
        </p>
        <p className="type-display text-[30px] text-encre sm:text-[38px]">
          149&nbsp;€ pour le faire avec vous.
        </p>
      </div>
    </section>
  );
}

function WaitlistSection() {
  return (
    <section id="waitlist" className="border-t border-plume-18 bg-aile">
      <div className="mx-auto w-full max-w-[1120px] px-6 py-20">
        <div className="mx-auto max-w-[560px]">
          <h2 className="type-display text-[28px] sm:text-[34px]">
            Recevez votre accès à l&apos;ouverture
          </h2>
          <p className="mt-3 text-[16px] text-plume">
            Grue ouvre commune par commune. Inscrivez-vous : vous saurez votre rang, et vous
            passerez dans l&apos;ordre.
          </p>
          <div className="mt-8">
            <WaitlistForm />
          </div>
        </div>
      </div>
    </section>
  );
}

function Footer() {
  return (
    <footer className="border-t border-plume-18">
      <div className="mx-auto flex w-full max-w-[1120px] flex-wrap items-center justify-between gap-4 px-6 py-10">
        <CraneMark size={22} className="text-plume" />
        <div className="flex items-center gap-6 text-[13.5px] text-plume">
          <Link href="/mentions-legales" className="transition-colors duration-150 hover:text-encre">
            Mentions légales
          </Link>
          <span>Fait en Bretagne.</span>
        </div>
      </div>
    </footer>
  );
}
