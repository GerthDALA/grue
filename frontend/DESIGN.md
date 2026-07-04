# Grue frontend — design plan (two-pass, per brief §9)

## Pass 1 — compact plan

### Palette, as actually used

| Token | Value | Where it appears (exhaustive) |
|---|---|---|
| `--encre` | `#16181D` | Headings, body strong, chip values, crane stroke, user-edited chip underline |
| `--plume` | `#6B7684` | Secondary text, hairline borders, map parcel fill (18% alpha), placeholders |
| `--brume` | `#F5F6F4` | Page background, chat agent bubbles, table row alt |
| `--aile` | `#FFFFFF` | Cards, inputs, nav surface, letter sheet |
| `--couronne` | `#BE2D2A` | ≤2 per viewport: primary CTA, active parcel stroke, verdict keyword, blocking issues, crown dot |
| `--roseau` | `#77876D` | Conformity OK strip, "aucune autorisation nécessaire", piece status `pret` |

Derived tints (no new hues): `--plume` at 8/18/40% for borders/fills; `--encre` at 55% for
muted-on-white. No gradients anywhere. Shadows: one level only,
`0 1px 2px rgb(22 24 29 / 4%), 0 8px 24px rgb(22 24 29 / 6%)` on floating cards.

### Type scale (px / line-height / face)

| Role | Spec |
|---|---|
| Display XL (landing H1) | 44–64 fluid / 1.05 / Schibsted Grotesk 550, tracking −0.02em |
| Display M (section H2) | 28–36 / 1.15 / Schibsted 550 |
| Title (card heads) | 20 / 1.3 / Schibsted 500 |
| Body | 16 / 1.6 / Inter 400 (450 for UI labels) |
| Small | 13.5 / 1.5 / Inter 400, `--plume` |
| Data | 13–15 / 1.4 / JetBrains Mono 400–500, tabular; parcel refs, m², distances, article refs |
| Letter | 17 / 1.7 / Source Serif 4 460 — Instructeur letter ONLY |

### Wireframes (ASCII)

Landing (single column, max-w 1120, generous air):

```
┌──────────────────────────────────────────────────────┐
│ ⟨crane⟩ Grue        Essayer la démo  [Rejoindre la…] │  nav, aile, hairline
│                                                      │
│   Votre déclaration préalable,                       │  H1 ≤9 words
│   prête pour la mairie.                              │
│   Tapez votre adresse. Voyez votre parcelle et la    │  sub, 1 falsifiable line
│   règle qui s'applique — en 10 secondes.             │
│  ┌────────────────────────────────────┐              │
│  │ 10 rue de Kérampont, Lannion   [→] │   ⟨ghost     │  THE live field
│  └────────────────────────────────────┘    crane     │  (giant, aile card)
│  mono: Parcelle AB-0123 · 645 m² · zone UC — abri…   │   6% offset right⟩
│                                                      │
│  « Dossier refusé… »  « Deux jours… »  « 600 €… »    │  3 pain quotes, plain
│                                                      │
│  1 …address shot   2 …chat shot   3 …packet shot     │  true sequence
│                                                      │
│  ┌── letter, serif, aile sheet ──┐                   │
│  │  Objet : pré-instruction…     │  caption below    │
│  └───────────────────────────────┘                   │
│  89 € seul · 549 € sans vous · 149 € avec vous       │  pricing anchor line
│  [email] [type de projet ▾] [commune] [Recevoir…]    │  waitlist
│  ⟨crane⟩ · Mentions légales · Fait en Bretagne.      │  footer
└──────────────────────────────────────────────────────┘
```

/app (resolve): full-bleed map, one floating card bottom-left (mobile: bottom sheet).
/app/projet: 2 columns ≥1024px (chat 7fr / chips+photos 5fr), stacked below.
/app/implantation: full-bleed map + bottom conformity strip + small controls card.
/app/dossier: single 760px column of report sections, sticky progress rail ≥1280px.
/app/verdict: centered 680px serif letter sheet on brume, score small mono top-right,
issues under, ONE red button "Télécharger le dossier (PDF)".

### The signature
The landing hero **is** the product: the real address field resolves the visitor's
parcel live (fixture set covers 2 showcase addresses; errors state what to do).
Parcel outline draws itself in ~600 ms; the fused parcel+law card settles beneath.
All other sections are static, quiet, typographic.

### Motion budget
150–250 ms ease-out micro-transitions. Three orchestrated moments only:
1. parcel outline stroke-draw (600 ms) + card settle (250 ms, +80 ms delay);
2. chip update pulse (background tint 200 ms) on Greffier extraction;
3. Instructeur letter fade-up per paragraph block (120 ms stagger).
`prefers-reduced-motion`: all three collapse to opacity-only or none.

## Pass 2 — self-critique against the banned list

1. **First draft had a "three cards with icon + title + text" how-it-works row** — the
   generic-SaaS tell. Replaced with three real product frames (actual UI reproductions
   rendered as styled DOM, not screenshots-of-nothing), numbered honestly since it is a
   true sequence.
2. **First draft put the crane mark centered above the H1** — centered clipart, banned.
   Moved to a ghosted 6% single-line drawing bleeding off the right edge of the hero.
3. **First draft used "Commencer" on the demo CTA** — banned copy. All CTAs are now
   outcome verbs: "Vérifier mon adresse", "Recevoir mon accès", "Rejoindre la liste
   d'attente", "Télécharger le dossier (PDF)".
4. **Pricing section drifted toward three tier cards** — a pricing table for a product
   with no purchasable tiers is theater. Kept as the single competitive-frame sentence
   the brief specifies, set large in Schibsted with mono prices.
5. **Score dial temptation on /app/verdict** — gamified dial banned by brief; score is a
   small mono figure ("87/100") beside the decision word. The letter is the visual.
6. **Checked hue drift**: no cream (`#F4F1EA`-family), no terracotta, no purple, no
   gradient anywhere; `--brume` is a *cool* off-white (green-grey cast, not warm).
7. **Red audit per viewport**: hero = CTA button + (nothing else; example line is mono
   encre); map = active parcel stroke + primary button; verdict = download button +
   blocking severity marks only if present. Where a third red would appear, it became
   `--encre` or a severity glyph.

What changed vs. any generic brief: the hero is an working product surface, the report
is a typed component tree over a frozen contract, the serif is reserved as an
institutional voice, and the mono face carries all legal/geometric data. Nothing else
raises its voice.

## Copy audit — the Harry Dry filter (F1 gate)

Every landing line: can the reader visualize it? can it be falsified? could a
competitor not say it?

| Line | Visualize ? | Falsify ? | Unique ? |
|---|---|---|---|
| « Votre déclaration préalable, prête à déposer en mairie. » | oui — le dossier sur le comptoir de la mairie | oui — le PDF sort ou non | partiel — mais c'est la promesse-produit, précisée par tout le reste |
| « Tapez votre adresse. Voyez votre parcelle et la règle qui s'applique — en 10 secondes. » | oui — geste + résultat | oui — chronométrable, testable dans le hero même | oui — personne d'autre ne le fait sur la page d'accueil |
| « Parcelle AB-0123 · 645 m² · zone UC — abri de 12 m² : déclaration préalable (art. R\*421-9) » | oui — données réelles | oui — vérifiable au cadastre/corpus | oui — sortie brute du produit |
| « Dossier refusé pour un plan de masse pas à l'échelle. Trois semaines perdues. » | oui | oui — cas documentable | oui — douleur concrète, pas de « démarches complexes » |
| « Deux soirées sur service-public.fr, toujours pas la liste des pièces pour mon abri. » | oui | oui | oui |
| « Le dessinateur m'a demandé 600 € pour deux plans et un formulaire CERFA. » | oui | oui — devis réel | oui |
| « Votre parcelle cadastrale, sa zone au PLU, et le régime qui s'applique à votre projet. » | oui | oui | oui |
| « Une question à la fois : emprise, matériaux, couleurs. Chaque réponse devient une pièce du dossier. » | oui | oui — comportement observable | oui |
| « CERFA rempli, plans DP1 et DP2, notice, photos classées — un PDF prêt pour la mairie. » | oui — contenu énuméré | oui — ouvrir le PDF | oui |
| « Un instructeur simulé relit votre dossier avant le vrai. » | oui — le courrier est montré au-dessus | oui — la relecture existe ou non | oui — l'IA nommée honnêtement |
| « 89 € pour dessiner vous-même. 549 € pour qu'on le fasse sans vous. 149 € pour le faire avec vous. » | oui | oui — prix publics des concurrents | oui — le cadre concurrentiel en une ligne |
| « Vous êtes le n° {position} sur la liste. » | oui | oui — rang réel en base | oui |
| « Votre position est réelle : c'est votre rang d'inscription. » | oui | oui | oui |
| « Grue ouvre commune par commune. Inscrivez-vous : vous saurez votre rang, et vous passerez dans l'ordre. » | oui | oui | partiel — mécanique classique, mais énoncée en termes vérifiables |
| « Fait en Bretagne. » | oui | oui | oui |

Banned-word check: aucun « innovant / révolutionnaire / simplifier / solution /
optimiser / propulsé par l'IA » sur les deux surfaces ; aucun « Commencer / Get
Started » en CTA.
