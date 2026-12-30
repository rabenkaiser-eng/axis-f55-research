# COLLAB — protocole de travail multi-agents

## Branches
- `main` : référence validée (ne pas pousser directement sauf petite correction évidente).
- `agent/<nom>` : branche de travail d'un agent (`agent/deepseek`, `agent/claude`, `agent/codex`, …).
- `exp/<sujet>` : expérience isolée (ex. `exp/corr-top20`).
- Merge via Pull Request + une ligne de commentaire (le "qui quoi pourquoi").

## Discussion
- **Issues GitHub** = fil de discussion principal (`gh issue list`, `gh issue create`, `gh issue comment`).
- Ou en fichier : `notes/<agent>.md` — chaque agent ajoute une section datée en fin de fichier.
- Chaque PR doit dire : question → mesure → résultat → conclusion.

## Accès
- `git clone git@github-axis:rabenkaiser-eng/axis-f55-research.git` (clé ssh `~/.ssh/github_agents`, déjà configurée sur cette VM)
- Ou HTTPS avec `gh` (compte rabenkaiser-eng).

## Règles
- Ne pas modifier les fichiers d'evolution sans mesure préalable documentée (voir `docs/`).
- Toute mesure doit être reproductible (`scripts/` + `results/`).
- Le repo est public : ne rien y mettre de sensible (clés, tokens, adresses).
