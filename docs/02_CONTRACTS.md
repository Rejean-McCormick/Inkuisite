# Contrats et règles de correction

Les formats Inkui sont versionnés `1.0`; la version logicielle est `0.1.0`. Ils ne sont pas des versions du Kristal Framework. Les schémas JSON servent aux outils d’édition et à la validation structurelle. Le validateur Python ajoute les invariants croisés : sommes, clés correctes, empreintes et approbations.

## Banque et item

`inkui.bank/1.0` contient `id`, `title`, `items`. Chaque item a un `id` unique, un `course_ref`, un `objective_ref` qualifié par son cours, un `kind`, un `status`, une consigne `prompt`, des `points`, `sources`, `scoring` et `feedback`.

`sources[].content_hash` est une empreinte locale SHA-256. `locator` est un pointeur dans le contenu référencé. Pour les imports Ekole, l’empreinte porte sur les octets exacts de `BANQUE_ITEMS.json`; elle ne certifie pas les assertions du fichier. `upstream_item` conserve tous les champs originaux, y compris les conditions et variantes que la v0.1 ne sait pas exécuter.

`approval` enregistre la personne déclarée, la justification, la date avec fuseau, la portée `demo`/`teaching` et `content_digest`. Cette empreinte couvre tout l’item sauf `approval`. Elle détecte les modifications accidentelles, pas un acteur qui peut réécrire les fichiers et recalculer les empreintes.

## Types de réponse

| `kind` | Corrigé privé | Règle |
|---|---|---|
| `single_choice` | `correct_ids` de longueur 1 | Identifiant sélectionné exactement égal |
| `multiple_choice` | `correct_ids` | Égalité d’ensembles; zéro point si réponse incomplète ou choix supplémentaire |
| `numeric` | `expected`, `tolerance` | Valeur absolue de l’écart ≤ tolérance; tolérance absolue, jamais relative |
| `exact_text` | `accepted`, `case_sensitive`, `collapse_whitespace` | Normalisation Unicode NFC puis options explicites; aucune suppression d’accent ni similarité floue |
| `rubric` | `criteria` avec `id`, `description`, `max_points` | Scores humains par critère, bornés et tous présents |

Les nombres sont traités avec `Decimal`; les valeurs absolues sont limitées à 10^12 et à douze décimales de représentation. Virgule et point décimal sont admis. Pas de conversion d’unités, d’expression `1/2`, de NaN ou d’infini. Saisir `0,5` pour une moitié. Les booléens ne sont jamais des nombres.

Un QCM n’a ni pénalité ni crédit partiel dans cette version. Les choix inconnus/dupliqués sont rejetés. Une réponse automatique omise reçoit zéro et `unanswered`. Une production ouverte, même vide, reste en attente de décision humaine : le correcteur peut constater l’absence de preuve dans sa revue.

## Plan et examen

`inkui.blueprint/1.0` fournit un identifiant, un titre, une graine textuelle, une portée, une politique de rétroaction et des sections `{objective_ref, count}`. Un objectif n’apparaît qu’une fois. Une couverture insuffisante provoque un échec explicite; aucun item n’est réutilisé pour remplir artificiellement un quota.

`inkui.exam-private/1.0` fige le plan, les items approuvés, l’empreinte de la banque, l’ordre d’affichage des choix et l’identité locale d’examen. `inkui.exam-student/1.0` contient uniquement les champs nécessaires à la passation. Les scripts d’impression utilisent cette même projection.

## Tentative, revue et résultat

`inkui.attempt/1.0` référence `exam_id` et `exam_digest`, puis un objet `answers` indexé par les vrais identifiants d’items. Il n’existe aucune attribution de note à partir des positions des choix.

`inkui.reviews/1.0` référence `attempt_digest`. `items` associe les seuls items à grille à des décisions contenant `reviewer`, `reason`, `evidence`, `criteria_scores`, `feedback`, `next_step`. Une revue correspond au contenu exact de la tentative. Chaque soumission de revue est un snapshot complet des décisions humaines à retenir; les décisions antérieures demeurent dans le journal SQLite, mais ne sont pas fusionnées implicitement.

`inkui.result/1.0` distingue `graded_subtotal`, `pending_points`, `pending_count` et `max_points`. Le `score` global et le pourcentage n’apparaissent que lorsque tout est corrigé. `mastery_decision = not_inferred` est constant.

## Visibilité

`immediate` publie le résultat initial dès la remise, éventuellement provisoire. `on_release` renvoie seulement un accusé de remise jusqu’à publication explicite. Une nouvelle revue humaine remet le résultat en attente de publication, même en mode initial immédiat. Le résultat élève exclut les notes privées, l’identité du correcteur et les références internes.

Les fichiers produits par `grade` sont des résultats **privés**. La politique de visibilité s’applique à l’API élève et à `student_result`, pas à une personne disposant des fichiers privés du dépôt.
