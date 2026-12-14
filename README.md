# Délais de traitement des documents

**Le 30 novembre, 6 des 30 dossiers encore ouverts ont dépassé leur échéance.** Ce démonstrateur local de dématérialisation permet de retrouver ces six dossiers, leur responsable et leurs événements, puis de vérifier l’effet d’un rechargement. Les 300 documents sont fictifs. Seules leurs métadonnées sont simulées.

<!-- guide-start -->
[Guide de démonstration de deux pages](docs/guide.pdf) · [Vue détaillée en HD](docs/detail.png) · [Résultats des 7 tests](docs/verification.md)

[![File de traitement documentaire](docs/synthese.png)](docs/synthese.png)
<!-- guide-end -->

## Lancement

Depuis la racine du dépôt, dans un environnement virtuel Python 3.13 activé.

```sh
python -m pip install -r requirements.txt
python run.py
python test_ui.py
python -m streamlit run app.py
```

Ouvrir http://127.0.0.1:8501 et conserver l’arrêté du 30 novembre 2026. La première commande Python régénère les jeux d’exemple, les exports et lance les tests. Conserver toute donnée personnelle en dehors du dépôt.

## Démonstration en 90 secondes

1. Dans **Vue responsable**, comparer les 30 ouverts aux 270 clos. La médiane des dossiers clos est de 16 h. Le P90 atteint 27 h. Aucun de ces délais ne mesure le temps restant des dossiers ouverts.
2. Dans **File priorisée**, filtrer les retards et télécharger les six lignes. D-043 manque de référence fournisseur. L’équipe Achats doit obtenir cette information avant de clôturer.
3. Dans **Historique et contrôles**, suivre D-042. Le contrôle parvient après la clôture. Basculer entre les deux tris et constater que le statut reste traité. Rejouer le fichier et vérifier les 870 événements admis.

[File des actions](exports/file.csv) · [Journal complet](exports/audit.csv) · [Requête SQL](file.sql) · [Dictionnaire et hypothèses](docs/methode.md)

Ce cas de portfolio n’utilise aucun compte Zeendoc, aucun scan et aucune facture réelle.
