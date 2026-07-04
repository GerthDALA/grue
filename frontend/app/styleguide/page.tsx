import { CraneMark, CraneWordmark } from "@/components/CraneMark";
import {
  Card,
  ErrorNote,
  PrimaryButton,
  QuietButton,
  StatusLine,
  ZoneBadge,
} from "@/components/ui";

export const metadata = { title: "Grue — styleguide", robots: { index: false } };

const TOKENS = [
  { name: "--encre", value: "#16181D", role: "la nuque — titres, texte principal" },
  { name: "--plume", value: "#6B7684", role: "le plumage — texte secondaire, bordures, parcelle" },
  { name: "--brume", value: "#F5F6F4", role: "la brume du marais — fond de page" },
  { name: "--aile", value: "#FFFFFF", role: "la joue blanche — cartes, champs" },
  { name: "--couronne", value: "#BE2D2A", role: "la couronne — ≤ 2 par écran : CTA, verdict" },
  { name: "--roseau", value: "#77876D", role: "le roseau — états conformes, avec parcimonie" },
];

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="mt-16">
      <h2 className="type-title text-[22px] text-plume">{title}</h2>
      <div className="mt-5">{children}</div>
    </section>
  );
}

export default function Styleguide() {
  return (
    <main className="mx-auto w-full max-w-[1000px] px-6 py-16">
      <header className="flex items-end justify-between">
        <div>
          <CraneWordmark />
          <h1 className="type-display mt-6 text-[40px]">Styleguide</h1>
          <p className="mt-2 text-plume">
            Système Grue : tokens, échelle typographique, boutons, chips, cartes.
          </p>
        </div>
        <CraneMark size={96} className="text-encre/80 shrink-0" />
      </header>

      <Section title="Tokens">
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          {TOKENS.map((t) => (
            <Card key={t.name} className="overflow-hidden">
              <div className="h-16 border-b border-plume-18" style={{ background: t.value }} />
              <div className="px-4 py-3">
                <p className="type-data text-[13px]">{t.name}</p>
                <p className="type-data text-[12px] text-plume">{t.value}</p>
                <p className="mt-1 text-[13px] leading-snug text-plume">{t.role}</p>
              </div>
            </Card>
          ))}
        </div>
      </Section>

      <Section title="Échelle typographique">
        <div className="space-y-7">
          <div>
            <p className="type-data text-[12px] text-plume">Display XL · Schibsted Grotesk 550</p>
            <p className="type-display text-[56px]">Votre abri de 12 m².</p>
          </div>
          <div>
            <p className="type-data text-[12px] text-plume">Display M</p>
            <p className="type-display text-[32px]">La règle qui s&apos;applique chez vous</p>
          </div>
          <div>
            <p className="type-data text-[12px] text-plume">Title</p>
            <p className="type-title text-[20px]">Parcelle AB-0123 · Lannion</p>
          </div>
          <div>
            <p className="type-data text-[12px] text-plume">Body · Inter 16/1.6</p>
            <p className="max-w-[560px]">
              Vous déposez le dossier en mairie ; l&apos;administration a un mois pour répondre.
              Sans réponse au-delà, la déclaration est acceptée tacitement.
            </p>
          </div>
          <div>
            <p className="type-data text-[12px] text-plume">Data · JetBrains Mono</p>
            <p className="type-data text-[15px]">
              Parcelle AB-0123 · 645 m² · zone UC — abri 12 m² : DP (art. R*421-9)
            </p>
          </div>
          <div>
            <p className="type-data text-[12px] text-plume">
              Letter · Source Serif 4 — réservé au courrier de l&apos;Instructeur
            </p>
            <p className="type-letter max-w-[560px] text-[17px]">
              Après examen des pièces relatives au terrain sis 10 rue de Kérampont, votre dossier
              apparaît complet et cohérent en l&apos;état de la présente pré-instruction.
            </p>
          </div>
        </div>
      </Section>

      <Section title="Boutons">
        <div className="flex flex-wrap items-center gap-4">
          <PrimaryButton>Rejoindre la liste d&apos;attente</PrimaryButton>
          <QuietButton>Essayer la démo</QuietButton>
          <PrimaryButton disabled>Recevoir mon accès</PrimaryButton>
        </div>
        <p className="mt-3 text-[13.5px] text-plume">
          Règle du rouge : au plus deux éléments --couronne par écran.
        </p>
      </Section>

      <Section title="Chips (Change Contract)">
        <div className="flex flex-wrap gap-3">
          <span className="inline-flex items-baseline gap-2 rounded-lg border border-plume-18 bg-aile px-3 py-2">
            <span className="type-data text-[15px] font-[500]">12 m²</span>
            <span className="text-[13px] text-plume">Emprise au sol</span>
          </span>
          <span className="inline-flex items-baseline gap-2 rounded-lg border border-plume-18 bg-aile px-3 py-2">
            <span className="type-data border-b-2 border-encre text-[15px] font-[500]">4 m</span>
            <span className="text-[13px] text-plume">Largeur</span>
            <span className="type-data rounded bg-plume-08 px-1.5 py-0.5 text-[11px] text-encre">
              vous
            </span>
          </span>
          <span className="inline-flex items-baseline gap-2 rounded-lg border border-plume-18 bg-aile px-3 py-2">
            <span className="type-data text-[15px] font-[500]">bardage bois</span>
            <span className="text-[13px] text-plume">Matériaux</span>
          </span>
        </div>
        <p className="mt-3 text-[13.5px] text-plume">
          Une valeur posée par vous porte le soulignement encre et le marqueur « vous » — elle
          n&apos;est jamais écrasée par un agent.
        </p>
      </Section>

      <Section title="Cartes, états, badge de zone">
        <div className="grid gap-4 sm:grid-cols-2">
          <Card className="p-5">
            <div className="flex items-center justify-between">
              <p className="type-data text-[14px]">AB-0123</p>
              <ZoneBadge code="UC" type="U" />
            </div>
            <p className="type-title mt-2 text-[20px]">645 m² à Lannion</p>
            <p className="mt-1 text-[14.5px] text-plume">
              Déclaration préalable requise pour un abri de 12 m².
            </p>
          </Card>
          <div className="space-y-4">
            <StatusLine>Consultation du cadastre…</StatusLine>
            <p className="text-[15px] text-roseau">3,2 m de la limite — conforme.</p>
            <ErrorNote
              errorFr="Mode démo hors ligne : la donnée « tuile ortho z17 » n'est pas dans le cache."
              actionFr="Lancez `make preload` avec accès réseau, puis relancez la démo."
            />
          </div>
        </div>
      </Section>

      <Section title="La grue">
        <div className="flex items-end gap-10">
          <div className="text-center">
            <CraneMark size={16} className="text-encre" />
            <p className="type-data mt-2 text-[11px] text-plume">16px — rapport PDF</p>
          </div>
          <div className="text-center">
            <CraneMark size={28} className="text-encre" />
            <p className="type-data mt-2 text-[11px] text-plume">28px — nav</p>
          </div>
          <div className="text-center">
            <CraneMark size={160} className="text-encre" />
            <p className="type-data mt-2 text-[11px] text-plume">grande, fantôme 6 % en marge</p>
          </div>
        </div>
      </Section>
    </main>
  );
}
