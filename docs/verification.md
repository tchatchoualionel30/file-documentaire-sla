# Contrôles de la démonstration

Vérification locale du jeu de démonstration sous Python 3.13. La commande `python run.py` reproduit le calcul et les contrôles. Le scénario Streamlit a également été exécuté avec `python test_ui.py`.

```text
$ python run.py
test_champ_absent (test_file.Dossiers.test_champ_absent) ... ok
test_comptage (test_file.Dossiers.test_comptage) ... ok
test_frontiere (test_file.Dossiers.test_frontiere) ... ok
test_historique (test_file.Dossiers.test_historique) ... ok
test_idempotence (test_file.Dossiers.test_idempotence) ... ok
test_ordre (test_file.Dossiers.test_ordre) ... ok
test_rejet (test_file.Dossiers.test_rejet) ... ok
Ran 7 tests in 0.694s
OK
$ python test_ui.py
```

[Retour à la présentation](../README.md)
