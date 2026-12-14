# Examen civique · révision (outil personnel, non officiel)

Application web statique pour réviser sur téléphone les questions de connaissance de l'examen civique : carte de séjour pluriannuelle (CSP), carte de résident (CR) et naturalisation. Ce n'est **pas** un site officiel.

- Page en ligne (après activation de GitHub Pages) : https://produit-scalaire.github.io/BanqueExamenCivique/
- `index.html` : la page complète, en un seul fichier, qui fonctionne hors connexion.
- `questions.json` : les données fusionnées (516 questions).
- `source/` : `template.html`, `build_data.py` (fusion des sources), `build.py` (page), `donnees/` (fichiers sources), `outils/` (extraction des listes officielles), `ecarts.md` (écarts relevés automatiquement).

```
python source/build_data.py   # donnees/ -> questions.json + source/ecarts.md
python source/build.py        # template.html + questions.json -> index.html
```

## Fonctionnalités
- **Réviser** : cartes tirées au hasard, bouton « Révéler la réponse » qui affiche les réponses proposées et le volet « Pour comprendre » (fiche officielle et extrait officiel sourcé), volet « Niveau, thème, source ». Filtres par niveau (badges de couleur) et par thème. Option « Seulement les nouvelles ».
- **Examen blanc** : on choisit un niveau, puis 40 questions sont tirées et réparties entre les 5 thèmes au prorata de leur poids dans la liste. On s'auto-évalue (« Je savais » / « Je ne savais pas »). Le résumé donne le score sur 40, le seuil de 32 (80 %), le détail par thème, puis les questions à revoir et les questions sues, avec leurs réponses.
- **Déjà vues** : historique stocké dans le navigateur (localStorage), avec le dernier résultat en examen blanc (✓ / ✗). On peut réviser ses ✗ ou réinitialiser l'historique.

Limites : le vrai examen est un QCM de 45 minutes (une bonne réponse sur quatre), avec 28 questions de connaissance et 12 mises en situation. Les mises en situation ne sont pas publiques. Ici, il n'y a que des questions de connaissance, en réponse libre. Aucun distracteur QCM n'est inventé.

## Sources

### Questions : listes officielles du ministère de l'Intérieur
| Niveau | Source | Questions |
|---|---|---|
| CSP | [Liste officielle – CSP](https://formation-civique.interieur.gouv.fr/examen-civique/liste-officielle-des-questions-de-connaissance-csp/) (page web) | 191 lignes, 190 questions différentes |
| CR | [Liste officielle – CR](https://formation-civique.interieur.gouv.fr/examen-civique/liste-officielle-des-questions-de-connaissance-cr/) (page web) | 209 |
| Naturalisation | [Questions de connaissance – Nationalité française](https://www.immigration.interieur.gouv.fr/documentation/guides-textes-et-brochures/questions-de-connaissance-pour-lexamen-civique-nationalite-francaise.html) (PDF du 12/12/2025, publié le 12/01/2026) | 244 lignes, 243 questions différentes |

Une question qui figure dans plusieurs listes (même intitulé, à la casse et à la ponctuation près) n'apparaît qu'une fois, avec plusieurs badges : 122 questions sont dans ce cas (118 dans deux listes, 4 dans les trois). Les intitulés affichés sont **toujours ceux des listes officielles**.

Il existe bien une liste officielle propre à la naturalisation. La page « Informations générales sur l'examen civique » du site de la formation civique renvoie vers le site de la DGEF. Aucun jeu de données sur data.gouv.fr n'est publié par le ministère lui-même : tous les jeux « examen civique » sont publiés par des tiers.

### Réponses proposées : non officielles
Le ministère ne publie pas les réponses. Les réponses affichées viennent de jeux de données publiés par des tiers sur data.gouv.fr, sous Licence Ouverte 2.0 :
- `admin-civique-csp.json` : [Examen civique – CSP](https://www.data.gouv.fr/datasets/examen-civique-csp) (compte utilisateur « admin-civique » ; c'est le fichier `examencivique-csp.json`).
- `admin-civique-cr.json` : [Examen civique – CR](https://www.data.gouv.fr/datasets/examen-civique-cr) (même compte ; c'est le fichier `data-gouv-qcm-civique-resident-1-.json`).
- `leqcmcivique-cr.json` : [leqcmcivique.fr – CR](https://www.data.gouv.fr/datasets/examen-civique-carte-de-resident-questions-de-connaissances-officielles-et-propositions-de-reponses) (c'est le fichier `data-gouv-qcm-civique-resident.json`).
- `leqcmcivique-naturalisation.json` : [leqcmcivique.fr – Naturalisation](https://www.data.gouv.fr/datasets/examen-civique-naturalisation-questions-de-connaissances-officielles-et-propositions-de-reponses).

Quand plusieurs fichiers répondent à la même question, leurs formulations sont réunies, sans doublons.

### Choix du QCM : non publiés
À l'examen, chaque question est un QCM à 4 choix. Ni les listes officielles ni les fichiers de réponses ne publient ces choix (les fichiers ne donnent que les bonnes réponses). 155 questions n'ont pas de sens complet sans eux (« Parmi ces pays, lequel… », « La peine de mort est : ») ; elles sont repérées par mots-clés dans `build_data.py` et portent la mention « QCM à l'examen ». Aucun choix n'est inventé.

### Difficulté : estimée
Aucune source ne publie de niveau de difficulté par question : ni les listes du ministère, ni les jeux de réponses de data.gouv.fr (PrépaCivique, LeTestCivique, Coq Civique, leqcmcivique, admin-civique vérifiés en décembre 2026). Le champ `difficulte` est donc une estimation, affichée « (estimé) » dans la page. Elle dépend du **type de fait demandé**, reconnu par mots-clés dans l'intitulé (règles `DIFF_REGLES` de `build_data.py`, la première qui s'applique gagne ; le type retenu est dans `difficulte_type`) : **difficile** pour une date ou une année précise, un chiffre, un texte juridique ou un article, une règle administrative pointue ou un nom propre peu connu ; **facile** pour un symbole ou une fête nationale, une valeur de base, une règle de bon sens, la vie quotidienne ou la géographie de base ; **moyen** pour le reste (institutions, droits, histoire à connaître en détail). Répartition : 169 faciles, 250 moyennes, 97 difficiles. Elle sert aussi de filtre dans Réviser et Déjà vues.

Le livre payant de France Accueil (« 300 QCM corrigés ») n'a pas d'extrait gratuit et n'indique pas de difficulté ; ses choix et explications sont protégés et ne sont pas repris. 242 de ses 300 intitulés viennent des listes officielles, déjà présentes ici.

### Contexte officiel (volet « Pour comprendre »)
`contexte-officiel.json` : pour chaque question, affiché après la réponse.
- **Fiche officielle** de [formation-civique.interieur.gouv.fr](https://formation-civique.interieur.gouv.fr/fiches-par-thematiques/), choisie dans le thème qui porte la même étiquette que la question quand une fiche de ce thème convient. Les mentions légales de ce site interdisent la reproduction sans accord : la fiche est **seulement citée par un lien**, aucun texte n'en est repris.
- **Extrait officiel** (297 questions sur 516, dont 243 où l'extrait énonce la réponse attendue) : un paragraphe repris mot pour mot de [vie-publique.fr](https://www.vie-publique.fr/) ou de [service-public.gouv.fr](https://www.service-public.gouv.fr/), sites de l'État édités par la DILA, sous [Licence Ouverte Etalab 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/), avec le titre de la page, sa date et son lien. Les paragraphes candidats ont été trouvés par recherche plein texte puis relus un par un ; un extrait n'est gardé que s'il porte sur la question.
- Pour les 219 autres questions, aucun extrait officiel n'a été trouvé : rien n'est rédigé à la place, la fiche officielle sert de référence.

## Écarts entre les fichiers JSON et les listes officielles
Liste complète générée : [`source/ecarts.md`](source/ecarts.md).

**CSP (`examencivique-csp.json`, 190 questions) :**
- La page officielle contient 191 lignes, mais « Pour qui l'école est elle obligatoire ? » y figure deux fois : il y a donc 190 questions différentes.
- 4 questions sont reformulées dans le JSON (n° 24, 78, 99, 180). L'intitulé officiel est gardé, et les réponses aussi puisque le sens est le même. Exemple : JSON « La liberté d'expression : » ; officiel « Quelle proposition est correcte ? La liberté d'expression : ».
- Le n° 85 du JSON, « Quel texte de 1789 a fixé les libertés en France ? », ne figure pas dans la liste officielle. Il occupe la place de la question officielle « Comment s'appelle le texte qui énonce les droits et devoirs des personnes résidant en France ? ». Sa réponse n'est pas reprise ; cette question officielle reste **sans réponse proposée**, c'est la seule dans ce cas.

**CR :**
- `data-gouv-qcm-civique-resident-1-.json` (admin-civique) : les 209 intitulés sont identiques à la liste officielle.
- `data-gouv-qcm-civique-resident.json` (leqcmcivique.fr, 84 Ko) : mêmes 209 questions dans le même ordre, mais ce n'est pas un doublon. Les réponses diffèrent pour 79 questions, et l'intitulé du n° 48 ajoute « sans élection ». Ce n'est pas une liste de naturalisation. Les deux jeux de réponses sont réunis.

**Naturalisation (`leqcmcivique-naturalisation.json`, 258 questions) :**
- Le PDF officiel compte 244 lignes. « Qui peut se présenter aux élections présidentielles ? » y figure deux fois, et une cellule ne contient que « ? » (page 9).
- 15 questions du JSON ne figurent pas dans la liste officielle de naturalisation. 8 sont écartées, car elles ne sont dans aucune liste officielle (par ex. « Quelle oeuvre a été écrite par Victor Hugo ? », « Simone Veil … »). 7 figurent dans les listes CSP ou CR : leurs réponses sont ajoutées à ces questions, sans badge Naturalisation.
- « Que dit l'article 1er de la Constitution française ? » est classée en « Droits et devoirs » dans la liste de naturalisation, mais dans un autre thème ailleurs ; le premier thème est gardé.

## Présentation
Les couleurs s'inspirent du Système de Design de l'État (bleu France #000091, rouge Marianne #E1000F), avec le mode sombre automatique. La police Marianne n'est pas utilisée, car son usage est réservé aux sites de l'État ; la page utilise la police système. Il n'y a ni bloc-marque, ni logo, ni Marianne.
