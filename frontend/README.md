# Grue — frontend

Landing page + application de démonstration du copilote de déclaration préalable.
Next.js 16.2 (App Router, Turbopack), Tailwind CSS 4, MapLibre GL, TypeScript strict.
Tout le texte d'interface est en français ; code et commentaires en anglais.

## Démarrage

```bash
npm install

# Avec le backend (http://localhost:8000 — voir ../backend) :
npm run dev

# Sans backend — tout tourne sur les fixtures du contrat :
NEXT_PUBLIC_USE_FIXTURES=1 npm run dev

# Production
npm run build && npm start
```

| Variable | Effet |
|---|---|
| `GRUE_BACKEND_URL` | Cible du proxy same-origin `/api/*` (défaut `http://localhost:8000`) |
| `NEXT_PUBLIC_USE_FIXTURES=1` | Client API remplacé par le rejoueur de `lib/fixtures/*.json` |
| `NEXT_PUBLIC_DEMO=1` (ou `/app?demo=1`) | Session vitrine préchargée : adresse, brief, implantation |

## Surfaces

- `/` — landing : le hero **est** le produit (le champ d'adresse résout la parcelle
  du visiteur en direct), puis douleurs, trois étapes, courrier de l'Instructeur,
  ancre de prix, liste d'attente (`POST /api/waitlist`, rang réel).
- `/app` → `/app/projet` → `/app/implantation` → `/app/dossier` → `/app/verdict` —
  le parcours complet : carte IGN (tuiles proxifiées par le backend), chat du
  Greffier + chips à provenance (Change Contract), rectangle d'implantation avec
  distances live, rapport `DossierPayload` rendu 100 % côté client (pattern Heron),
  courrier serif de l'Instructeur et téléchargement du paquet PDF.
- `/styleguide` — tokens, échelle typographique, boutons, chips, états, la grue.

## Architecture

```
app/                    # routes (App Router) ; app/app/* = démo
components/
├── CraneMark.tsx       # la marque — deux traits + la couronne rouge
├── AddressField.tsx    # l'élément signature, partagé landing/app
├── map/                # MapCanvas (MapLibre + tuiles /api/tiles), RectangleTool
├── projet/             # ChipsPanel (provenance), PhotoGuide (DP6-DP8)
└── report/             # DossierReport : le payload typé → tout le rapport
lib/
├── contract.ts         # miroir gelé de backend/grue/contract.py (schema.json arbitre)
├── api.ts + client.ts  # interface GrueApi ; http-client / fixture-client
├── fixtures/           # copies committées (npm run sync-fixtures)
├── geo.ts              # aperçu planaire local (la vérité reste Lambert-93, backend)
└── session.ts          # un projet par navigateur (localStorage)
```

Principes hérités du contrat : le backend n'envoie jamais de présentation (les SVG
DP1/DP2 sont la seule exception, encadrés mais jamais modifiés) ; un champ posé par
l'utilisateur n'est jamais écrasé par un agent ; les erreurs `{code, error_fr,
action_fr}` sont affichées telles quelles.

Design : voir [DESIGN.md](DESIGN.md) (plan en deux passes, audit de copy) et
[DECISIONS.md](DECISIONS.md) (écarts et arbitrages).
