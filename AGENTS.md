<!-- koa-multilingual-v6-20261129:begin -->
> **Référence de développement multilingue :** [Architecture multilingue du dépôt](docs/MULTILINGUE_ARCHITECTURE.md). Elle décrit le fonctionnement cible achevé et prévaut sur les anciennes orientations linguistiques. Les [adaptations et vérifications du code](docs/CODE_A_METTRE_A_JOUR_MULTILINGUE.md) sont suivies séparément. Les états de version, preuves historiques, verrous et contrats d’exécution propriétaires restent inchangés.
<!-- koa-multilingual-v6-20261129:end -->

# Instructions de développement Inkuisite

- Le produit est **Inkuisite**, alias **Inkui**. Il fabrique les examens, corrige et donne rétroaction.
- Lire README et docs/01_ARCHITECTURE.md avant une modification de responsabilité.
- Conserver les sources et leur statut; aucun item Ekole ne devient approuvé implicitement.
- Ne pas transformer une production ouverte en corrigé textuel exact sans justification pédagogique explicite.
- Ne pas envoyer de corrigé, grille privée ou `upstream_item` dans la projection élève.
- Un score incomplet reste `null`. Ne pas inférer la maîtrise.
- Les contenus `content/ekole-review` sont des brouillons importés, pas un référentiel validé.
- Ne pas inventer une compatibilité Kristal v10/SemantiK v6-v7; utiliser les contrats réellement disponibles.
- Aucun appel externe au runtime par défaut; SemantiK est un adaptateur optionnel, sans fallback trompeur.
- Exécuter `python -m unittest discover -s tests -v` et `python tools/demo.py` pour toute modification de correction.
- Ne jamais versionner `data/`, `out/`, des copies élèves réelles ou des secrets.
