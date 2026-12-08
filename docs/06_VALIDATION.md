# Validation de la livraison 0.1.0

Date : 2026-10-09. Exécution locale Linux/Python. Les contrôles ci-dessous décrivent les vérifications réellement effectuées; ils ne constituent pas une validation pédagogique des items.

## Vérifications exécutées

| Contrôle | Résultat |
|---|---|
| `python -m unittest discover -s tests -v` | 44 tests réussis |
| Démonstration complète `tools/demo.py` | 4 points automatiques, résultat provisoire sans note finale, puis 6/6 après revue synthétique |
| Import de l’archive Ekole fournie | 202 banques, 2 183 items; tous conservés en brouillons |
| `tools/catalogue.py --verify` | Toutes les banques importées conformes au validateur Inkui; totaux concordants |
| Syntaxe `inkui/web/app.js` | `node --check` réussi |
| HTTP local | Ressources statiques, démarrage, remise, relecture du résultat et rejet d’une remise modifiée vérifiés |
| Séparation élève/correcteur | Corrigés privés absents des objets élèves; chemins de banques et base non servis |
| Publication différée | Résultats masqués avant publication; nouvelle revue masquée jusqu’à republication |
| Requête SemantiK candidate | Acceptée par `CommunicationRequest.from_dict` du snapshot joint |
| JSON des contrats | Syntaxe JSON contrôlée; règles métier testées avec le validateur Python |
| ZIP de livraison | Intégrité ZIP et manifeste de tous les fichiers contrôlés lors de l’empaquetage |

## Risques couverts par les tests

- Modification du contenu après approbation et modification d’un examen figé.
- Réutilisation d’une revue pour une autre réponse.
- Confusion entre portée démo et portée enseignement.
- Réponses absentes, choix supplémentaires, choix inconnus ou dupliqués.
- Valeurs numériques non finies, booléens, nombres hors bornes et tolérance de bord.
- Somme des barèmes, critères manquants et note humaine hors barème.
- Conservation des accents, casse et espaces selon la politique explicite.
- Injection HTML dans les consignes imprimées.
- Origines HTTP étrangères et hôtes inattendus.
- Relecture d’une remise identique et refus de modification après remise.

## Non exécuté ou non revendiqué

**Rendu visuel Chromium : non exécuté.** Playwright est disponible dans l’environnement, mais le navigateur Chromium/headless-shell ne l’est pas. Les tentatives de lancement ont échoué avant toute navigation; aucune capture visuelle n’est présentée comme validée. Le test facultatif `tests/browser_smoke.cjs` est fourni pour exécution locale.

La matrice GitHub Actions Windows/Python 3.10/3.12 est fournie, mais n’a pas été exécutée sur GitHub dans cette conversation. Le lancement `.bat`/PowerShell n’a pas été testé sur un ordinateur Windows.

Les schémas JSON Schema sont fournis, mais aucun validateur JSON Schema tiers n’était disponible dans cet environnement. La validation exécutable repose sur Inkui; le contrôle SemantiK utilise son vrai parseur de modèle. Une acceptation de modèle ne prouve ni la disponibilité d’un profil GF ni la fidélité d’un rendu linguistique.

Aucune réalisation SemantiK avec un RuntimeSet de production, aucun import Moodle, aucune publication GitHub, aucune authentification multi-utilisateur et aucune passation avec des élèves n’ont été testés.

## Rejouer

```powershell
py -3 -m unittest discover -s tests -v
py -3 tools\demo.py
py -3 tools\catalogue.py --verify
py -3 tools\package.py
```

Pour le test navigateur facultatif, dans un environnement de développement disposant de Node et d’un accès au téléchargement des navigateurs : installer Playwright (`npm install --no-save playwright`), installer Chromium (`npx playwright install chromium`), lancer `py -3 -m inkui serve`, puis `node tests/browser_smoke.cjs`. Les captures sont placées dans `out/browser/`. Ce test est séparé des tests Python sans dépendance externe.
