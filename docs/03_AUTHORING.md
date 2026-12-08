# Rédiger et qualifier les examens

## Partir des vrais contenus

Le dossier `content/ekole-review/` contient les 202 banques converties. Le rapport `import-report.json` associe chaque banque à sa source et à son empreinte. `tools/catalogue.py` imprime les identifiants, les chemins et le nombre d’items pour retrouver une banque sans deviner son nom de fichier.

```powershell
py -3 tools\catalogue.py
```

Les 2 183 items ont le statut `draft`, conformément au statut amont `a_revoir`. L’importeur conserve les champs source au complet. Il ne convertit pas une consigne orale en réponse textuelle exacte et ne déduit pas une bonne réponse à partir d’un paragraphe.

Pour FR-004, consulter aussi `examples/ekole/GRILLE_MAITRISE.md` et `PLAN_EVALUATION.md`. La banque d’items ne suffit pas à porter toutes les conditions de maîtrise. Les copies de ces deux documents sont incluses pour montrer cette dépendance; les autres grilles restent dans le dépôt Ekole d’origine.

## Qualifier un item importé

1. Copier la banque dans un dossier de travail; conserver `upstream_item` et `sources`.
2. Lire les critères, grilles, contraintes d’accessibilité, variantes et conditions de preuve du cours.
3. Choisir le type de réponse adéquat. En l’absence d’un corrigé formalisé sûr, garder `rubric`.
4. Remplacer le critère provisoire `review-required` par une vraie grille. Définir les maximums et le total cohérent.
5. Adapter les consignes et les rétroactions en conservant leur fidélité aux sources.
6. Valider le fichier; faire enregistrer la revue par la personne responsable.

```powershell
py -3 -m inkui validate travail\ma-banque.json
py -3 -m inkui approve travail\ma-banque.json --item qc-pri-fr-004-q-001 --reviewer "Responsable pédagogique" --reason "Grille et conditions de passation revues" --scope teaching --out travail\ma-banque-approuvee.json
```

La commande enregistre la décision; elle ne remplace pas une revue pédagogique et n’authentifie pas le nom du correcteur. Le placeholder `review-required` bloque l’approbation. Toute modification d’un item déjà approuvé demande de remettre son statut à `draft`, puis de refaire la revue.

## Créer un plan

Exemple après qualification d’un item FR-004 :

```json
{
  "format": "inkui.blueprint/1.0",
  "id": "lecture-fr004-01",
  "title": "Lecture observée",
  "seed": "session-001",
  "scope": "teaching",
  "feedback_policy": "on_release",
  "sections": [
    {"objective_ref": "qc-pri-fr-004/obj-1", "count": 1}
  ]
}
```

L’année, le cycle et l’étape relèvent du contexte de parcours Ekole. Inkui sélectionne les objectifs indiqués par le plan; il ne transforme pas les vagues de rédaction en périodes scolaires. Pour un examen couvrant plusieurs cours, réunir leurs items qualifiés dans une banque et ajouter les quotas d’objectifs correspondants.

## Variantes générées

```powershell
py -3 -m inkui generate examples\multiplication-template.json --seed variante-a --count 12 --out travail\multiplications.json
```

Le gabarit fournit les bornes; le moteur calcule les produits avec l’arithmétique entière. Il ne génère ni distracteurs fantaisistes ni difficulté psychométrique. Toutes les variantes restent en brouillons. La version 0.1 ne possède pas un générateur générique pour toutes les disciplines.

## Rétroaction

Écrire `correct`, `incorrect` et `next_step` comme des éléments indépendants. Expliquer ce que la réponse montre, donner le repère exact, puis une action réalisable. Ne pas attribuer une incompréhension générale à partir d’un seul item. Pour une grille, la rétroaction vient des observations inscrites par la personne qui corrige.
