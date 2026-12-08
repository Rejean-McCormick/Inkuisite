# Exploitation locale et livraison

## Pré-requis et installation

Python 3.10+. La bibliothèque standard suffit. Depuis la racine : `python -m inkui --help`. Une installation éditable facultative est possible avec `python -m pip install -e .`; les ressources de démonstration et de l’interface sont incluses dans le paquet.

Le lancement par défaut charge la banque synthétique. Pour utiliser une banque qualifiée :

```powershell
py -3 -m inkui serve --bank travail\ma-banque-approuvee.json --blueprint travail\mon-plan.json --port 8871 --db data\inkui.sqlite3
```

Le serveur ne propose pas d’option d’écoute publique. Il sert trois ressources statiques autorisées, jamais le répertoire du dépôt. L’accès local à la machine reste un accès de confiance. La protection de l’origine et des hôtes empêche les appels web étrangers ordinaires; ce n’est pas un système d’authentification scolaire.

## Corriger les productions ouvertes remises dans le navigateur

```powershell
py -3 -m inkui attempts
py -3 -m inkui inspect-attempt IDENTIFIANT --out out\tentative-privee.json
```

L’identifiant apparaît dans la liste des tentatives. Il donne accès à la tentative locale et doit être traité comme une référence privée. Le fichier d’inspection contient l’examen privé, la réponse, le résultat et le journal.

Créer ensuite un fichier de revue sur le modèle `examples/demo-reviews.json`. Son `attempt_digest` est celui du résultat de cette tentative, pas celui d’un autre exemple. Les `criteria_scores` doivent couvrir chaque critère, avec des scores dans les limites indiquées. `evidence` décrit l’observation; `reason` motive la décision; `feedback` et `next_step` sont destinés à l’élève.

```powershell
py -3 -m inkui review-attempt IDENTIFIANT travail\revue.json --out out\resultat-revu.json
py -3 -m inkui release-attempt IDENTIFIANT --reviewer "Responsable pédagogique"
```

L’élève utilise « Actualiser le résultat ». Une revue nouvelle masque le résultat jusqu’à la publication explicite. Les anciennes décisions restent dans le journal; le fichier de revue actuel représente l’ensemble complet des décisions humaines à conserver, sans fusion implicite.

## Persistance

- SQLite : `data/inkui.sqlite3` par défaut, sous le répertoire courant.
- Une tentative remise n’est plus modifiable; répéter la même remise est idempotent.
- Chaque création, remise, revue et publication a une entrée de journal.
- Le navigateur conserve la tentative et son brouillon dans le stockage de session de l’onglet.
- La suppression du stockage de session empêche la reprise automatique; l’administrateur local peut encore inspecter la base.

Le journal n’est ni une signature cryptographique ni un registre distant inviolable. Un utilisateur ayant accès aux fichiers peut modifier la base. Les corrections humaines sont déclaratives. L’atelier ne gère pas les classes, rôles, consentements, politiques de rétention ou sauvegardes distribuées.

## Sauvegarde

Arrêter le serveur avant de copier `data/inkui.sqlite3`. Conserver les banques qualifiées, plans, snapshots privés et résultats dans un emplacement contrôlé. Ne pas ajouter `data/`, `imports/`, `out/` ou les tentatives au dépôt Git. `.gitignore` les exclut par défaut.

## Paquet de livraison

```powershell
py -3 tools\package.py
```

Cette commande fabrique `dist/Inkuisite_0.1.0.zip`, avec les fichiers directement à la racine du ZIP. Elle exclut les données de fonctionnement, les caches, les sorties de test et les métadonnées Git. Elle produit un manifeste SHA-256 et vérifie l’intégrité de l’archive.

## Limites de l’atelier

Le bouton « Commencer » ouvre de nouvelles tentatives sans restriction institutionnelle. Il convient aux essais et à une passation locale supervisée; pas à un examen surveillé déployé sur Internet. Il n’existe pas de verrouillage d’examen, de limite de temps opposable, de surveillance ni de protection contre le propriétaire de la machine.

Avant un déploiement multi-utilisateur, construire une couche d’identité, d’autorisation, de séparation des établissements et de conservation des données; faire tester la projection LMS. Ne pas exposer simplement ce serveur derrière un proxy public.
