# Règles pour ce dépôt

- Ne jamais ajouter de ligne `Co-Authored-By` ni aucune mention d'attribution Claude (Claude-Session, "Generated with Claude Code", etc.) dans les messages de commit, les PR ou les fichiers.
- Les mises à jour se poussent directement sur `main` (GitHub Pages sert la racine de `main`). Demander l'accord avant chaque push.
- Chaîne de génération : `python source/build_data.py` (questions.json + source/ecarts.md), puis `python source/build.py` (index.html). Ne pas modifier index.html ni questions.json à la main.
- Adresses du dépôt et de la page : constantes `REPO_URL` / `PAGE_URL` de `source/build.py`.
- Les intitulés affichés sont ceux des listes officielles ; les réponses sont des propositions de tiers, toujours présentées comme non officielles. Ne jamais inventer de réponses ni de distracteurs présentés comme officiels.
- Avant de pousser, vérifier sur mobile (375 px et 360 px, thème clair et sombre) : Réviser, Examen blanc (question + résultats), Déjà vues.
