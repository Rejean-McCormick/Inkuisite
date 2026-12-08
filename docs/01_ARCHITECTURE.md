# Architecture et responsabilités

Décision de départ de l’utilisateur : **Inkuisite fabrique les examens, corrige et donne la rétroaction.** Inkui est le nom court, pas un second moteur.

## Frontières

| Composant | Autorité conservée |
|---|---|
| Kristal / Kristall | Connaissances, assertions, provenance et identité sémantique |
| UCKK / Ekole | Organisation scolaire, cours, parcours, pages et navigation |
| Inkuisite | Plan d’examen, sélection d’items, gabarits autorisés, correction, résultats et rétroactions |
| Personne responsable | Qualification pédagogique, barèmes des productions ouvertes, décisions de maîtrise |
| SemantiK Architect | Réalisation linguistique du sens fourni explicitement |
| Moodle | Exécution LMS, comptes, activités et carnet de notes, via une future projection |
| Médiathèque | Références et droits des médias; aucune copie arbitraire par Inkui |

Inkui ne réorganise pas les 202 Kristals. Un examen peut sélectionner des objectifs provenant de plusieurs cours. Un parcours regroupe des cours; il n’est pas lui-même assimilé à un cours Moodle.

## Chaîne de travail

1. Lire une banque structurée ou produire des variantes à partir d’un gabarit borné.
2. Conserver l’original et ses références; enregistrer les items comme brouillons.
3. Définir le corrigé, la grille et les rétroactions; vérifier les contraintes de passation.
4. Enregistrer la revue et l’empreinte du contenu approuvé.
5. Assembler les quotas d’objectifs à partir des seuls items approuvés dans la portée demandée.
6. Figer le snapshot privé et produire la projection élève par liste blanche.
7. Recevoir une tentative liée à cet examen exact.
8. Corriger les types déterministes; laisser les autres en attente.
9. Enregistrer les observations humaines et publier le résultat selon la politique retenue.

## Modules

`validation.py` est le validateur exécutable faisant autorité. `exams.py` assemble et projette. `grading.py` corrige. `generation.py` fournit les variantes contrôlées et l’enregistrement de revue. `storage.py` conserve les tentatives. Les adaptateurs ne possèdent pas les sources externes.

La graine, le plan, les données de banque et la version du code doivent être conservés pour reproduire une livraison. La sélection utilise un classement par SHA-256 de tableaux JSON stables; elle ne dépend pas d’un générateur aléatoire implicite. Les choix sont corrigés par leurs identifiants, pas leurs numéros d’affichage.

## Invariants

- Aucun brouillon ne devient une question distribuable automatiquement.
- Une approbation `demo` n’est pas une approbation `teaching`.
- Une modification du contenu invalide son approbation; repasser en brouillon pour réviser.
- Les sources sont référencées avec une empreinte d’octets ou de JSON canonique explicitée.
- Le résultat incomplet a `score = null` et `percentage = null`.
- Une note ne vaut pas reconnaissance de maîtrise, d’un diplôme ou d’un niveau scolaire.
- La requête SemantiK candidate n’autorise pas une substitution par prose générée librement.
- Les fonctions de projection élève ne copient jamais l’objet privé entier.

## Réalisation linguistique

La v0.1 utilise des consignes et rétroactions rédigées dans les banques. Le snapshot SemantiK fourni admet des communications bornées, éventuellement plusieurs énoncés, listes ou notices. Inkui n’utilise pas SemantiK pour inventer des connaissances, des distracteurs ou un barème.

Le futur plan de communication doit distinguer consigne, choix, explication de correction et prochaine action; chaque obligation est rattachée à un élément explicite. Le premier adaptateur candidat livré ne projette que le **statut de correction**. Il ne prétend pas avoir formalisé le sens complet des messages rédigés.
