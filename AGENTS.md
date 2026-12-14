# Instructions pour Codex (et tout autre assistant)

**Avant toute action, lis le fichier `CLAUDE.md` en entier, à la racine du dépôt : c'est le guide du projet et toutes ses règles s'appliquent à toi**
(partout où il dit « Claude », lis « l'assistant »).

Rappel des règles les plus importantes (le détail est dans `CLAUDE.md`) :

1. C'est un outil de production utilisé chaque jour par l'agence : prudence avant chaque changement.
2. Tout le site tient dans `index.html`. Interface en français, vouvoiement, apostrophes typographiques (’ « ») dans les textes affichés.
3. Avant de mettre en ligne : vérifier la syntaxe des blocs `<script>` (`node --check`), ouvrir l'aperçu local (`node .claude/apercu.mjs`) et parcourir toutes les pages : aucune erreur en console, « Auto-test : 20/20 réussis ».
4. SQL : toujours montrer le script et attendre l'accord avant de l'exécuter. Jamais de `drop`, `truncate` ou `delete` sur `app_state`.
5. Si un champ des données partagées change : augmenter `APP_BUILD`.
6. Mise en ligne = `git pull` puis `git add` / `commit` / `push` sur `main` (le site se met à jour en 1 à 2 minutes).
7. Ne jamais commiter de mot de passe ni de clé : la clé de données reste dans `.env` (ignoré par git).
8. À la fin de chaque tâche : résumé en français, sans jargon (ce qui a changé, ce qui a été testé, le SQL exécuté, ce qu'il reste à faire).
