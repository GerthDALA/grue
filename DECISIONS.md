# DECISIONS.md — écarts et arbitrages (une ligne de justification chacun)

Convention du brief §10 : chaque déviation est consignée ici avec sa raison.

1. **Réseau bloqué à la construction** — l'environnement de build refuse `api-adresse.data.gouv.fr` et `apicarto.ign.fr` (politique réseau du bac à sable) : les clients HTTP réels sont testés sur réponses enregistrées, et `make preload` fait la vraie passe réseau sur une machine connectée.
2. **Jeu d'amorçage synthétique étiqueté (`grue/seeds.py`)** — pour développer/tester/générer les fixtures hors ligne sans fabriquer de données en silence : chaque entrée est marquée `synthetic=1` en cache, `synthetic: true` dans la ParcelCard, `X-Grue-Synthetic` sur les tuiles, et mention visible sur les plans/PDF ; `make preload` purge ces entrées.
3. **URLs sources du corpus non vérifiées à la construction** — même cause réseau : les seuils encodés sont ceux, stables, du Code de l'urbanisme, mais la vivacité des URLs doit être contrôlée avec `make verify-sources` avant démo ; la clôture reste `confidence: "unverified"` (dépend d'une délibération communale).
4. **Interfaces §7 définies côté backend** — le brief frontend n'était pas joint à cet espace de travail : `grue/contract.py` fait foi et `contract/schema.json` (généré) est l'arbitre committé, comme prévu par le contrat.
5. **Ajout additif `PUT/GET /api/fields`** — le Change Contract exige que l'utilisateur puisse poser/éditer des champs `source: "user"` (les chips sont `editable`) ; aucun endpoint du contrat gelé ne le permettait : ajout documenté, sans modification des endpoints existants.
6. **Mapping CERFA calculé en Python, Rédacteur limité au texte** — plus fort que le brief (qui demandait d'écraser les surfaces de l'agent) : les valeurs numériques ne passent jamais par le LLM, l'agent ne rédige que notice et libellés descriptifs.
7. **Mode dégradé assumé `GRUE_AGENT_FALLBACK=template`** — sans `ANTHROPIC_API_KEY`, notice et verdict sont assemblés depuis des gabarits déterministes et marqués `notice_source: "template"` / `generated_by: "precheck"` ; sans ce drapeau, l'API échoue bruyamment (`agent_indisponible`). Jamais de simulation silencieuse.
8. **Tests de cohérence Instructeur 3× marqués `live`** — ils exigent le LLM réel (clé API) ; la partie déterministe (précontrôles, défaut semé détecté 3/3, réinjection des écarts omis par l'agent) tourne partout.
9. **Annotation d'insertion en surcouche CSS du PDF** — le repère posé par l'utilisateur (x, y relatifs + libellé) est dessiné par WeasyPrint sur la page DP6 ; pas de retouche d'image (la photo reste intacte).
10. **`rotation_deg` horaire depuis le nord** — convention écran/boussole côté frontend ; conversion vers le sens trigonométrique dans `placement_rectangle_l93`.
11. **Position waitlist = rang d'insertion** — `COUNT(*) WHERE id <= rang`, idempotent par e-mail : un compte réel, jamais un chiffre inventé.
12. **SVG remplacés par leur statut dans le JSON envoyé à l'Instructeur** — l'agent contrôle la présence des pièces, pas le dessin ; les documents complets restent dans le payload du frontend et le PDF.
