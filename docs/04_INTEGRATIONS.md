# Intégrations : ce qui est réellement branché

## Ekole

L’adaptateur `adapters/ekole.py` lit le format réel `qc.learning-item-bank/1.0` trouvé dans le pack fourni. Il accepte un fichier, un dossier de Kristals, une racine de dépôt contenant `kristals/`, ou un ZIP. Il lit les archives sans les extraire. Les fichiers sources ne sont jamais modifiés.

Le chemin et le hachage sont des références de workspace. Ils ne sont pas présentés comme des identités d’état sémantique. L’importeur ne prétend pas valider le Framework Kristal complet.

## Kristal v10 et contrats SemantiK

Le contexte Ekole fourni utilise Kristal v10/GitHub. Le snapshot SemantiK fourni documente une frontière portable `semantik.kristal-v6.communication-projection/1.0` et un contexte Kristal/Kristall `7.0.0-draft.3.2`. Ces indications appartiennent à des contrats et couches différents; Inkui ne renomme pas les versions pour simuler leur compatibilité.

La connexion cible est : référence exacte du Kristal hébergé → projection pédagogique explicitement qualifiée → items Inkui → obligations de communication → SemantiK. La résolution réseau des identités v10, les états cristallisés, leur preuve de publication et l’adaptateur correspondant restent à connecter au Framework réel.

## SemantiK Architect

L’adaptateur appelle la façade observée dans le snapshot joint :

```python
from semantik_architect.adapters.inbound.python_sdk.sdk import SemantikArchitect
client = SemantikArchitect.from_runtime_root(runtime_root, sa_version="1.0.0")
result = client.render(communication_request)
```

L’installation SemantiK est séparée. Il faut un RuntimeSet réellement qualifié, les artefacts PGF/GF, les lexiques, les profils de capacité et leurs preuves de conformité. Aucune dépendance à une version supposée de PyPI n’est ajoutée.

```powershell
py -3 -m inkui semantik-candidate out\resultat-complet.json --item demo-q5 --out out\sa-candidat.json
```

Le résultat contient une enveloppe `status = profile_not_released` et `communication_request`. Le profil candidat `inkui-feedback-1` et le prédicat `inkui:predicate/has-assessment-outcome` doivent être implémentés et qualifiés côté SemantiK. Ce profil ne fait pas partie des profils livrés dans le snapshot reçu. Le candidat projette seulement le statut de correction, pas la totalité de l’explication ni de la remédiation.

Après qualification seulement, extraire le champ `communication_request` dans un fichier et exécuter :

```powershell
py -3 -m inkui semantik-render out\communication-request.json --runtime-root "C:\mycode\SemantiK\runtime" --out out\communication-result.json
```

L’adaptateur transmet les erreurs et ne les masque pas avec un texte prétendument produit par SemantiK. Dans l’atelier actuel, tous les textes viennent de la banque et sont identifiés comme tels.

## Moodle

Le contrat cible devra conserver `exam_id`, l’état de la banque, les identifiants d’items, les critères et les règles de publication. La projection ne doit pas établir une équivalence systématique entre un Kristal et un cours Moodle.

Cette livraison ne contient pas d’écriture Moodle, d’export Moodle XML certifié, de synchronisation du carnet de notes, de LTI ni de comptes élèves. Ces fonctions nécessitent un adaptateur testé contre la version exacte de Moodle retenue. Les JSON élève/privé constituent les premières surfaces d’échange Inkui; ils ne sont pas annoncés comme des imports Moodle natifs.

## Médias et productions orales

Les sources multimédias pourront être référencées depuis la Médiathèque. La v0.1 conserve le contexte amont, mais ne capture ni audio, ni vidéo, ni document téléversé. Une personne peut noter une observation sans enregistrement. L’absence de transcription ou de reconnaissance vocale ne doit jamais provoquer une note inventée.
