# Grue

**Copilote de déclaration préalable de travaux (DP)** — prototype de validation.

Tapez votre adresse : Grue résout votre parcelle cadastrale et la règle qui
s'applique, conduit l'entretien du Greffier, place le projet sur la carte, assemble
le dossier (CERFA, plans DP1/DP2, notice, photos), le fait relire par un
« instructeur simulé », et produit le paquet PDF prêt pour la mairie.

Deux moitiés, un contrat gelé entre les deux :

- [`backend/`](backend/) — FastAPI : géodonnées (BAN, IGN), moteur de règles
  déterministe, agents (Greffier, Vision, Instructeur), plans SVG, PDF.
- [`frontend/`](frontend/) — Next.js 16 : landing page (liste d'attente) + démo
  guidée sur carte IGN ; le rapport est rendu 100 % côté client depuis
  `DossierPayload` ([frontend/README.md](frontend/README.md)).

> Démo de validation : pas d'authentification, une session par projet, SQLite,
> localhost. Le dossier produit ne vaut pas dépôt.

```
adresse ──► BAN ──► parcelle (API Carto) ──► zone PLU (GPU) ──► détermination
                                                                    │
conversation (Greffier) ──► brief + provenance des champs ──────────┤
photos (Vision) ──► matériaux + notes qualité (jamais de mesure) ───┤
placement sur carte ──► distances aux limites (shapely, Lambert-93) ┤
                                                                    ▼
                       DossierPayload ──► Instructeur Simulé ──► PDF A4
```

## Principes non négociables

1. **Le LLM ne touche jamais au texte de loi.** Chaque seuil du Code de
   l'urbanisme vit dans [`backend/rules/corpus.json`](backend/rules/corpus.json)
   (versionné, articles, sources, `confidence`). Les agents reçoivent des
   extraits injectés et citent des ids — jamais de droit « de mémoire ».
2. **Toute géométrie est déterministe.** Les plans sont des SVG paramétriques
   produits par du code Python ; un LLM n'émet jamais de coordonnée ni de dessin.
3. **Toute arithmétique est déterministe.** Surfaces, distances et comparaisons
   de seuils sont calculées en Python (shapely, Lambert-93 / EPSG:2154). Un
   nombre sorti d'un LLM est une entrée non fiable, revalidée ou ignorée.
4. **Change Contract.** Chaque champ du projet porte sa provenance
   (`user | agent | vision | ban | apicarto | gpu`). Un champ posé par
   l'utilisateur n'est jamais écrasé par un agent : la tentative devient une
   *suggestion*, affichée séparément.
5. **Contextes isolés.** L'Instructeur Simulé est un appel API neuf qui ne
   reçoit que le dossier assemblé + extrait de corpus + grille de relecture —
   zéro historique de conversation (isolation vérifiée par test AST).
6. **Le cache est une fonctionnalité de premier rang.** Toute réponse externe
   (BAN, API Carto, tuiles IGN) est cachée dans SQLite. `DEMO_OFFLINE=1` sert
   le cache seul et **échoue bruyamment** sur un miss — jamais de donnée
   fabriquée en silence.

## Démarrage rapide

Prérequis : Python 3.11+, [uv](https://docs.astral.sh/uv/), Node 20+, et les
bibliothèques système de WeasyPrint (Pango/Cairo — présentes sur la plupart des
distributions).

```bash
# Backend
make install          # venv + dépendances
make test             # 83 tests (moteur de règles, géométrie, contrat, API, PDF)

# Avec accès réseau : précharge les vraies données des adresses vitrines
make preload

# Sans réseau : jeu d'amorçage synthétique explicitement étiqueté
make seed-sample

make dev              # API sur http://localhost:8000 (docs: /docs)
make demo             # mode démo : DEMO_OFFLINE=1, cache seul
make offline-check    # gate M8 : parcours vitrine complet, réseau coupé

# Frontend (second terminal)
cd frontend && npm install
npm run dev           # http://localhost:3000, proxy /api/* vers :8000
# — ou sans backend du tout :
NEXT_PUBLIC_USE_FIXTURES=1 npm run dev
```

Parcours démo scénarisé : `make seed-sample && make demo` d'un côté,
`npm run dev` de l'autre, puis <http://localhost:3000/app?demo=1> — session
vitrine préchargée jusqu'au courrier de l'instructeur. Adresses vitrines :
« 10 Rue de Kérampont 22300 Lannion » et « 8 Rue Aristide Briand 88000 Épinal ».

Parcours minimal en `curl` :

```bash
S=$(curl -s -X POST localhost:8000/api/session | jq -r .session_id)
curl -s "localhost:8000/api/resolve?session=$S&address=10+Rue+de+Kérampont+22300+Lannion" | jq .determination
curl -s -X PUT localhost:8000/api/fields -H 'content-type: application/json' \
  -d "{\"session_id\":\"$S\",\"field\":\"archetype\",\"value\":\"abri\"}"
curl -s -X PUT localhost:8000/api/fields -H 'content-type: application/json' \
  -d "{\"session_id\":\"$S\",\"field\":\"emprise_m2\",\"value\":12}"
curl -s -X PUT localhost:8000/api/placement -H 'content-type: application/json' \
  -d "{\"session_id\":\"$S\",\"anchor_lat\":48.73262,\"anchor_lon\":-3.45846,\"rotation_deg\":-12,\"width_m\":4,\"length_m\":3}" | jq .conformity_notes_fr
curl -s "localhost:8000/api/dossier?session=$S" | jq '.determination.verdict'
curl -s -o dossier.pdf "localhost:8000/api/packet.pdf?session=$S"
```

## API (contrat §7, gelé)

| Méthode | Route | Rôle |
|---|---|---|
| `POST` | `/api/session` | Nouvelle session (un projet) |
| `GET` | `/api/resolve?address=&session=` | BAN → parcelle → zone → détermination, en un appel (`ParcelCard`) |
| `POST` | `/api/chat` | Tour du Greffier : réponse + `chip_updates` structurés |
| `PUT/GET` | `/api/fields` | Édition utilisateur des chips (`source: "user"`) — ajout documenté |
| `POST` | `/api/photos` | Photo multipart (rôles `dp6/dp7/dp8`) → `PhotoMeta` |
| `PUT` | `/api/photos/{id}/annotation` | Repère d'insertion posé par l'utilisateur (page DP6 du PDF) |
| `PUT` | `/api/placement` | Rectangle WGS84 → distances aux limites + notes de conformité |
| `GET` | `/api/dossier` | `DossierPayload` complet (CERFA, notice, pièces, cohérence) |
| `POST` | `/api/instructeur` | Relecture isolée → `InstructeurVerdict` (score, courrier de mairie) |
| `GET` | `/api/packet.pdf` | Paquet A4 : couverture, DP1, DP2, CERFA, notice, photos, courrier |
| `POST` | `/api/waitlist` | Inscription → `{position}` (compte réel) |
| `GET` | `/api/tiles/{layer}/{z}/{x}/{y}` | Proxy tuiles IGN (ortho / plan), cache agressif |

- **Arbitre du contrat** : [`backend/contract/schema.json`](backend/contract/schema.json)
  (généré depuis `grue/contract.py` par `make schema`).
- **Fixtures** : [`backend/contract/fixtures/`](backend/contract/fixtures/) —
  régénérées par code (`make fixtures`), y compris le dossier à défaut semé
  (CERFA 12 m² / plan 15 m²) et deux sessions vitrines complètes.
- **Erreurs** : payload français `{code, error_fr, action_fr}`, rendu tel quel
  par le frontend.

## Les trois agents (Claude, `claude-sonnet-4-6`)

| Agent | Rôle | Garde-fous |
|---|---|---|
| **Greffier** | Élicitation conversationnelle (une question par tour, justifiée) | Extrait de corpus injecté ; sorties JSON strictes ; valeurs revalidées en Python ; Change Contract |
| **Vision** | Matériaux/couleurs + note qualité par photo | Le schéma structuré **ne contient aucun champ dimensionnel** : une photo ne mesure jamais ; la couche d'état le refuse aussi |
| **Instructeur Simulé** | Relecture complète, courrier de mairie, score /100 | Module isolé (aucun import d'état/conversation, testé par AST) ; écarts pré-calculés par le backend et réinjectés si l'agent les omet ; température 0 |

Sans `ANTHROPIC_API_KEY`, l'API échoue bruyamment (`agent_indisponible`) ; avec
`GRUE_AGENT_FALLBACK=template`, notice et verdict passent en gabarits
déterministes **assumés** (`notice_source: "template"`, `generated_by: "precheck"`).

## Moteur de règles

`determine(brief, zoning)` est pur et testé à toutes les bornes (5, 10, 20, 40,
100, 150 m², ±0,1) : abri/annexe, piscine (couverture 1,80 m), extension (seuil
20/40 m² selon zone U d'un PLU et total ≤ 150 m²), clôture (incertitude encodée
honnêtement : « DP recommandée — dépend d'une délibération communale »), façade,
et surcharges (secteur protégé / abords de monument → orientation ABF ;
total > 150 m² → architecte obligatoire). La phrase de verdict est assemblée
depuis les gabarits du corpus — le contenu juridique n'est jamais généré.

## Données externes & mode hors ligne

| Source | Usage |
|---|---|
| [BAN](https://api-adresse.data.gouv.fr) | adresse → coordonnées + code INSEE |
| [IGN API Carto — cadastre](https://apicarto.ign.fr) | point → polygone de parcelle, section, numéro, contenance |
| [IGN API Carto — GPU](https://apicarto.ign.fr) | point → zone d'urbanisme (U/AU/A/N), libellé, partition |
| [IGN Géoplateforme WMTS](https://geoservices.ign.fr) | tuiles ortho + plan, servies via `/api/tiles` |

`make preload` remplit le cache avec les vraies réponses (et purge le jeu
synthétique). L'environnement de développement de ce dépôt n'avait pas d'accès
réseau vers ces domaines : un jeu d'amorçage **synthétique, explicitement
étiqueté** (`make seed-sample`) permet de tout exercer hors ligne — le drapeau
`synthetic` est propagé jusque sur les plans et le PDF. Voir
[DECISIONS.md](DECISIONS.md).

## Frontend

Le frontend consomme exclusivement le contrat ci-dessus, en same-origin (proxy
`/api/*` → backend ; les tuiles IGN passent par `/api/tiles`, jamais en direct).

- **Landing** (`/`) : le hero est le produit — le champ d'adresse résout la
  parcelle du visiteur en direct ; liste d'attente avec rang réel.
- **Démo** (`/app` → `/app/verdict`) : carte IGN, chat du Greffier avec chips à
  provenance (Change Contract rendu visible : une valeur posée par vous porte le
  marqueur « vous » et n'est jamais écrasée), implantation drag & rotate avec
  distances live, rapport complet rendu client-side depuis `DossierPayload`
  (pattern Heron — changer l'apparence du rapport ne touche jamais le backend),
  courrier serif de l'Instructeur, PDF.
- **Mode fixtures** : `NEXT_PUBLIC_USE_FIXTURES=1` rejoue
  `backend/contract/fixtures/` — chaque écran est démontrable sans backend.
- Détails : [frontend/README.md](frontend/README.md),
  [frontend/DESIGN.md](frontend/DESIGN.md),
  [frontend/DECISIONS.md](frontend/DECISIONS.md).

## Description GitHub (à coller dans les réglages du dépôt)

> Copilote d'urbanisme pour particuliers : tapez votre adresse, voyez votre
> parcelle et la règle qui s'applique, et repartez avec votre déclaration
> préalable prête à déposer — relue par un instructeur simulé. FastAPI + Next.js,
> moteur de règles déterministe, démo jouable hors ligne.

## Arborescence

```
backend/
├── grue/
│   ├── contract.py        # modèles Pydantic du contrat §7 (gelé)
│   ├── cache.py           # cache disque des réponses externes (SQLite)
│   ├── resolve.py         # adresse → parcelle → zone → détermination
│   ├── state.py           # état projet + Change Contract (provenances)
│   ├── seeds.py           # jeu d'amorçage synthétique étiqueté
│   ├── geo/               # BAN, API Carto, tuiles WMTS, Lambert-93, shapely
│   ├── rules/             # chargement corpus + moteur determine()
│   ├── agents/            # Greffier, Vision, Rédacteur, Instructeur (isolé)
│   ├── plans/             # DP1/DP2 en SVG paramétrique déterministe
│   ├── dossier/           # assemblage DossierPayload + PDF WeasyPrint
│   └── api/               # routes FastAPI, erreurs françaises
├── rules/corpus.json      # corpus juridique versionné (construit à la main)
├── contract/              # schema.json (arbitre) + fixtures/ (générées)
├── scripts/               # preload, seed, fixtures, schema, offline-check
└── tests/                 # 83 tests, gates M0→M8
frontend/
├── app/                   # routes : landing, /styleguide, /app/* (démo)
├── components/            # CraneMark, AddressField, map/, projet/, report/
├── lib/                   # contract.ts (miroir gelé), GrueApi (http + fixtures), geo
└── fonts/                 # woff2 auto-hébergées (Schibsted, Inter, JetBrains, Source Serif)
```

## Hors périmètre (assumé)

Auth, paiements, analyse de règlement de PLU (le zonage GPU suffit), permis de
construire, plans cotés depuis photos (DP4/DP5 restent `bientot`), envoi
d'e-mails, déploiement, projets multi-parcelles, tout HTML de présentation hors
gabarit PDF, tout relecteur humain réel ou suggéré.

## Licence

Prototype de démonstration — pas de licence explicite pour l'instant.
